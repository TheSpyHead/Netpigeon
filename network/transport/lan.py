import socket
import threading
import json
import time
from core.config import UDP_PORT, TCP_PORT, BEACON_INTERVAL, PEER_TIMEOUT
from core import identity
from core.events import incoming
from network.discovery import _local_ips, _broadcast_addrs
from network.transport.base import Transport, NeighborInfo

def _frame(data: bytes) -> bytes:
    return len(data).to_bytes(4, 'big') + data

def _recv_exact(sock, n):
    buf = b''
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError('peer closed connection mid-frame')
        buf += chunk
    return buf

def _read_frame(sock) -> bytes:
    length = int.from_bytes(_recv_exact(sock, 4), 'big')
    return _recv_exact(sock, length)

class LanTransport(Transport):
    link_type = 'lan'

    def __init__(self):
        super().__init__()
        self._neighbors = {}
        self._manual = set()
        self._lock = threading.Lock()
        self._running = False
        self.tcp_port = TCP_PORT
        self._tcp_ready = threading.Event()
        self._server_sock = None

    def add_manual_target(self, ip):
        host, port = self._parse_target(ip)
        if not host:
            return
        self._manual.add((host, port))
        threading.Thread(target=self._hello_target, args=(host, port or TCP_PORT), daemon=True).start()

    def host_addresses(self):
        ips = set(_local_ips())
        ips.add('127.0.0.1')
        return [f'{ip}:{self.tcp_port}' for ip in sorted(ips)]

    def listen_port(self):
        return self.tcp_port

    def start(self):
        self._running = True
        threading.Thread(target=self._tcp_listen, daemon=True).start()
        self._tcp_ready.wait(1.0)
        for target in (self._beacon_loop, self._discovery_listen, self._cleanup_loop):
            threading.Thread(target=target, daemon=True).start()

    def stop(self):
        self._running = False
        if self._server_sock:
            try:
                self._server_sock.close()
            except OSError:
                pass

    def _parse_target(self, target):
        target = (target or '').strip()
        if not target:
            return (None, None)
        if '://' in target:
            target = target.rsplit('://', 1)[1]
        if target.count(':') == 1:
            host, port_s = target.rsplit(':', 1)
            try:
                return (host.strip(), int(port_s))
            except ValueError:
                return (target, None)
        return (target, None)

    def _beacon(self, directed=False):
        payload = {
            'type': 'beacon',
            'self_id': identity.SELF_ID,
            'name': identity.get_name(),
            'avatar': identity.get_avatar(),
            'tcp_port': self.tcp_port,
        }
        if directed:
            payload['directed'] = True
        return json.dumps(payload).encode()

    def _beacon_loop(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        while self._running:
            beacon = self._beacon()
            for addr in _broadcast_addrs():
                try:
                    sock.sendto(beacon, (addr, UDP_PORT))
                except OSError:
                    continue
            directed = self._beacon(directed=True)
            for ip, _port in list(self._manual):
                try:
                    sock.sendto(directed, (ip, UDP_PORT))
                except OSError:
                    continue
            time.sleep(BEACON_INTERVAL)

    def _discovery_listen(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if hasattr(socket, 'SO_REUSEPORT'):
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
            except OSError:
                pass
        try:
            sock.bind(('', UDP_PORT))
        except OSError:
            incoming.put({'type': 'net_error', 'port': UDP_PORT, 'what': 'discovery'})
            return
        while self._running:
            try:
                data, addr = sock.recvfrom(2048)
                msg = json.loads(data.decode())
                sid = msg.get('self_id')
                if not sid or sid == identity.SELF_ID:
                    continue
                if msg.get('directed'):
                    self._manual.add((addr[0], msg.get('tcp_port') or TCP_PORT))
                self._register_neighbor(sid, msg.get('name', '?'), msg.get('avatar'), addr[0], msg.get('tcp_port') or TCP_PORT)
            except (OSError, ValueError, KeyError):
                continue

    def _register_neighbor(self, sid, name, avatar, ip, port=TCP_PORT):
        if sid == identity.SELF_ID:
            return
        with self._lock:
            is_new = sid not in self._neighbors
            info = NeighborInfo(self_id=sid, name=name, avatar=avatar, link_type='lan', last_seen=time.time(), extra={'ip': ip, 'port': port})
            self._neighbors[sid] = info
        self._emit_neighbor('join' if is_new else 'update', sid, info)

    def _cleanup_loop(self):
        while self._running:
            time.sleep(5)
            now = time.time()
            with self._lock:
                gone = [sid for sid, info in self._neighbors.items() if now - info.last_seen > PEER_TIMEOUT]
                for sid in gone:
                    del self._neighbors[sid]
            for sid in gone:
                self._emit_neighbor('leave', sid, None)

    def _resolve_endpoint(self, peer_id):
        with self._lock:
            info = self._neighbors.get(peer_id)
            if not info:
                return (None, None)
            return (info.extra.get('ip'), info.extra.get('port') or TCP_PORT)

    def _send_raw(self, ip, frame, port=TCP_PORT):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        try:
            sock.connect((ip, port))
            sock.sendall(_frame(identity.SELF_ID.encode()))
            sock.sendall(_frame(frame))
            return True
        except OSError:
            return False
        finally:
            sock.close()

    def send_to(self, peer_id, frame):
        ip, port = self._resolve_endpoint(peer_id)
        if not ip:
            return False
        return self._send_raw(ip, frame, port)

    def broadcast(self, frame, exclude=None):
        with self._lock:
            endpoints = [(sid, info.extra.get('ip'), info.extra.get('port') or TCP_PORT) for sid, info in self._neighbors.items()]
        for sid, ip, port in endpoints:
            if ip and sid != exclude:
                self._send_raw(ip, frame, port)

    def _hello_payload(self, msg_type='hello'):
        return json.dumps({
            'type': msg_type,
            'from': identity.SELF_ID,
            'name': identity.get_name(),
            'avatar': identity.get_avatar(),
            'tcp_port': self.tcp_port,
        }).encode()

    def _hello_target(self, ip, port):
        if not ip or not port:
            return False
        self._tcp_ready.wait(1.0)
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(4)
        try:
            sock.connect((ip, port))
            sock.sendall(_frame(identity.SELF_ID.encode()))
            sock.sendall(_frame(self._hello_payload()))
            reply = json.loads(_read_frame(sock).decode())
            if reply.get('type') == 'hello_ack' and reply.get('from'):
                self._register_neighbor(
                    reply['from'],
                    reply.get('name', '?'),
                    reply.get('avatar'),
                    ip,
                    reply.get('tcp_port') or port,
                )
            return True
        except (OSError, ValueError, ConnectionError):
            return False
        finally:
            sock.close()

    def _tcp_listen(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            except OSError:
                pass
        try:
            sock.bind(('', TCP_PORT))
        except OSError:
            try:
                sock.bind(('', 0))
            except OSError:
                incoming.put({'type': 'net_error', 'port': TCP_PORT, 'what': 'messaging'})
                self._tcp_ready.set()
                return
        sock.listen(16)
        self.tcp_port = sock.getsockname()[1]
        self._server_sock = sock
        self._tcp_ready.set()
        while self._running:
            try:
                conn, addr = sock.accept()
            except OSError:
                continue
            threading.Thread(target=self._handle_conn, args=(conn, addr), daemon=True).start()

    def _handle_conn(self, conn, addr):
        try:
            sender_id = _read_frame(conn).decode()
            frame = _read_frame(conn)
            try:
                msg = json.loads(frame.decode())
            except (ValueError, AttributeError):
                msg = None
            if isinstance(msg, dict) and msg.get('type') == 'hello':
                self._register_neighbor(
                    sender_id,
                    msg.get('name', '?'),
                    msg.get('avatar'),
                    addr[0],
                    msg.get('tcp_port') or TCP_PORT,
                )
                conn.sendall(_frame(self._hello_payload('hello_ack')))
                return
            self._emit_receive(sender_id, frame)
        except (OSError, ValueError, ConnectionError):
            pass
        finally:
            conn.close()

    def neighbors(self):
        with self._lock:
            return dict(self._neighbors)
