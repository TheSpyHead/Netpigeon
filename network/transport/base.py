from dataclasses import dataclass, field

@dataclass
class NeighborInfo:
    self_id: str
    name: str = '?'
    avatar: object = None
    link_type: str = 'lan'
    last_seen: float = 0.0
    extra: dict = field(default_factory=dict)

class Transport:
    link_type = 'base'

    def __init__(self):
        self._on_receive = None
        self._on_neighbor = None

    def set_on_receive(self, callback):
        self._on_receive = callback

    def set_on_neighbor_change(self, callback):
        self._on_neighbor = callback

    def _emit_receive(self, peer_id, frame):
        if self._on_receive:
            self._on_receive(peer_id, frame)

    def _emit_neighbor(self, event, peer_id, info):
        if self._on_neighbor:
            self._on_neighbor(event, peer_id, info)

    def start(self):
        raise NotImplementedError

    def stop(self):
        pass

    def send_to(self, peer_id, frame):
        raise NotImplementedError

    def broadcast(self, frame, exclude=None):
        raise NotImplementedError

    def neighbors(self):
        return {}
