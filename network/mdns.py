"""
Auto-discovery via the Node.js multicast daemon.

Spawns  network/mdns_host/discovery.js  and reads its JSON-line output.
Works with no internet and no router — uses link-local multicast
(239.255.43.21:50010) which travels over direct cables, ad-hoc Wi-Fi,
or any shared LAN without needing DHCP or internet.
"""
import json
import os
import shutil
import subprocess
import threading
import pathlib

_DAEMON = pathlib.Path(__file__).parent / 'mdns_host' / 'discovery.js'

_process: subprocess.Popen | None = None
_self_ips: list[str] = []
_lock = threading.Lock()

# Callbacks set by the app
_on_peer: callable | None = None   # fn(ip, port, name, peer_id)
_on_self: callable | None = None   # fn(ips)


def _node_exe() -> str | None:
    return shutil.which('node') or shutil.which('node.exe')


def available() -> bool:
    return _node_exe() is not None and _DAEMON.exists()


def start(self_id: str, name: str, port: int,
          on_peer=None, on_self=None) -> bool:
    """
    Launch the discovery daemon.  Returns True if started successfully.
    on_peer(ip, port, name, peer_id)  — called for every discovered peer.
    on_self(ips)                       — called with our own IP list.
    """
    global _process, _on_peer, _on_self

    if not available():
        return False

    node = _node_exe()
    _on_peer = on_peer
    _on_self = on_self

    try:
        _process = subprocess.Popen(
            [node, str(_DAEMON),
             '--id',   self_id,
             '--name', name,
             '--port', str(port)],
            stdout=subprocess.PIPE,
            stdin=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1,
        )
    except OSError:
        return False

    threading.Thread(target=_read_loop, daemon=True).start()
    return True


def _read_loop():
    global _self_ips
    proc = _process
    if not proc or not proc.stdout:
        return
    for line in proc.stdout:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue

        kind = msg.get('type')
        if kind == 'self':
            with _lock:
                _self_ips = msg.get('ips', [])
            if _on_self:
                _on_self(list(_self_ips))

        elif kind == 'peer':
            ip   = msg.get('ip')
            port = msg.get('port', 50001)
            name = msg.get('name', '?')
            pid  = msg.get('id', '')
            if ip and _on_peer:
                _on_peer(ip, port, name, pid)


def get_self_ips() -> list[str]:
    with _lock:
        return list(_self_ips)


def stop():
    global _process
    proc = _process
    if not proc:
        return
    try:
        if proc.stdin:
            proc.stdin.write('stop\n')
            proc.stdin.flush()
        proc.terminate()
    except OSError:
        pass
    _process = None
