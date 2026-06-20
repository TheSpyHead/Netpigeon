import threading

class TransportManager:

    def __init__(self, transports):
        self.transports = list(transports)
        self._on_receive = None
        self._on_neighbor = None
        self._lock = threading.Lock()
        for t in self.transports:
            t.set_on_receive(self._handle_receive)
            t.set_on_neighbor_change(self._handle_neighbor)

    def set_on_receive(self, callback):
        self._on_receive = callback

    def set_on_neighbor_change(self, callback):
        self._on_neighbor = callback

    def _handle_receive(self, peer_id, frame):
        if self._on_receive:
            self._on_receive(peer_id, frame)

    def _handle_neighbor(self, event, peer_id, info):
        if self._on_neighbor:
            self._on_neighbor(event, peer_id, info)

    def start(self):
        for t in self.transports:
            t.start()

    def add_transport(self, transport):
        if any((t.link_type == transport.link_type for t in self.transports)):
            return False
        transport.set_on_receive(self._handle_receive)
        transport.set_on_neighbor_change(self._handle_neighbor)
        with self._lock:
            self.transports.append(transport)
        transport.start()
        return True

    def has_transport(self, link_type):
        return any((t.link_type == link_type for t in self.transports))

    def stop(self):
        for t in self.transports:
            t.stop()

    def neighbors(self):
        merged = {}
        for t in self.transports:
            for sid, info in t.neighbors().items():
                merged.setdefault(sid, info)
        return merged

    def send_to(self, peer_id, frame):
        for t in self.transports:
            if peer_id in t.neighbors():
                if t.send_to(peer_id, frame):
                    return True
        return False

    def broadcast(self, frame, exclude=None):
        for t in self.transports:
            t.broadcast(frame, exclude=exclude)

    def link_type_of(self, peer_id):
        for t in self.transports:
            if peer_id in t.neighbors():
                return t.link_type
        return None

    def add_manual_target(self, ip):
        for t in self.transports:
            if hasattr(t, 'add_manual_target'):
                t.add_manual_target(ip)

    def host_addresses(self):
        for t in self.transports:
            if hasattr(t, 'host_addresses'):
                return t.host_addresses()
        return []

    def listen_port(self):
        for t in self.transports:
            if hasattr(t, 'listen_port'):
                return t.listen_port()
        return None
