import json
import time
import threading
from collections import OrderedDict
from core.config import TTL, GOSSIP_INTERVAL, PEER_TIMEOUT_MESH, SEEN_CACHE_MAX, SEEN_TTL
from core import identity
from core.events import incoming, outgoing
from network.protocol import make_gossip

class Mesh:

    def __init__(self, manager):
        self.manager = manager
        self.peer_table = {}
        self._seen = OrderedDict()
        self._lock = threading.Lock()
        self._running = False

    def start(self):
        self._running = True
        self.manager.set_on_receive(self.handle_frame)
        self.manager.set_on_neighbor_change(self._on_neighbor)
        self.manager.start()
        for target in (self._watch_outgoing, self._gossip_loop, self._sweep_loop):
            threading.Thread(target=target, daemon=True).start()

    def _seen_before(self, msg_id):
        now = time.time()
        with self._lock:
            while self._seen:
                oldest_id, ts = next(iter(self._seen.items()))
                if now - ts > SEEN_TTL or len(self._seen) > SEEN_CACHE_MAX:
                    self._seen.popitem(last=False)
                else:
                    break
            if msg_id in self._seen:
                return True
            self._seen[msg_id] = now
            return False

    def _on_neighbor(self, event, peer_id, info):
        if event in ('join', 'update'):
            link = self.manager.link_type_of(peer_id) or (info.link_type if info else 'lan')
            self._upsert_peer(peer_id, info.name, info.avatar, hops=1, next_hop=peer_id, link_type=link)
        elif event == 'leave':
            self._drop_via(peer_id)

    def _upsert_peer(self, sid, name, avatar, hops, next_hop, link_type):
        if sid == identity.SELF_ID:
            return
        with self._lock:
            existing = self.peer_table.get(sid)
            is_new = existing is None
            if not is_new and hops > 1:
                better = hops < existing['hops']
                same_route = existing['next_hop'] == next_hop
                if not (better or same_route):
                    return
            self.peer_table[sid] = {'name': name, 'avatar': avatar, 'hops': hops, 'next_hop': next_hop, 'link_type': link_type, 'last_updated': time.time()}
        evt = 'peer_join' if is_new else 'peer_update'
        incoming.put({'type': evt, 'self_id': sid, 'name': name, 'avatar': avatar, 'hops': hops, 'link_type': link_type})

    def _drop_via(self, neighbor_id):
        removed = []
        with self._lock:
            for sid in list(self.peer_table):
                if sid == neighbor_id or self.peer_table[sid]['next_hop'] == neighbor_id:
                    del self.peer_table[sid]
                    removed.append(sid)
        for sid in removed:
            incoming.put({'type': 'peer_leave', 'self_id': sid})

    def _name_of(self, sid):
        if sid == identity.SELF_ID:
            return identity.get_name()
        with self._lock:
            entry = self.peer_table.get(sid)
        return entry['name'] if entry else sid[:8]

    def handle_frame(self, peer_id, frame):
        try:
            msg = json.loads(frame.decode())
        except (ValueError, AttributeError):
            return
        msg_id = msg.get('id')
        if not msg_id or self._seen_before(msg_id):
            return
        if msg.get('type') == 'gossip':
            self._merge_gossip(peer_id, msg)
            return
        to = msg.get('to')
        mine = to == identity.SELF_ID or to == 'broadcast'
        if mine:
            self._deliver(msg)
        if msg.get('ttl', 0) <= 0:
            return
        msg['ttl'] -= 1
        msg['hops'] = msg.get('hops', 0) + 1
        raw = json.dumps(msg, ensure_ascii=False).encode()
        if to == 'broadcast':
            self.manager.broadcast(raw, exclude=peer_id)
        elif not mine:
            self._route_unicast(to, raw, exclude=peer_id)

    def _deliver(self, msg):
        if msg.get('type') == 'chat':
            incoming.put({'type': 'chat', 'from': msg.get('from'), 'from_name': self._name_of(msg.get('from')), 'to': msg.get('to'), 'payload': msg.get('payload', {}), 'timestamp': msg.get('timestamp'), 'hops': msg.get('hops', 0)})

    def _route_unicast(self, dest, raw, exclude=None):
        with self._lock:
            entry = self.peer_table.get(dest)
            next_hop = entry['next_hop'] if entry else None
        if next_hop and self.manager.send_to(next_hop, raw):
            return
        self.manager.broadcast(raw, exclude=exclude)

    def _watch_outgoing(self):
        while self._running:
            msg = outgoing.get()
            msg_id = msg.get('id')
            if msg_id:
                self._seen_before(msg_id)
            raw = json.dumps(msg, ensure_ascii=False).encode()
            if msg.get('to') == 'broadcast':
                self.manager.broadcast(raw)
            else:
                self._route_unicast(msg['to'], raw)

    def _own_table_entries(self):
        entries = [{'self_id': identity.SELF_ID, 'name': identity.get_name(), 'avatar': identity.get_avatar(), 'hops': 0}]
        with self._lock:
            for sid, e in self.peer_table.items():
                entries.append({'self_id': sid, 'name': e['name'], 'avatar': e['avatar'], 'hops': e['hops']})
        return entries

    def _gossip_loop(self):
        while self._running:
            time.sleep(GOSSIP_INTERVAL)
            raw = make_gossip(identity.SELF_ID, self._own_table_entries())
            self.manager.broadcast(raw.encode())

    def _merge_gossip(self, peer_id, msg):
        link = self.manager.link_type_of(peer_id) or 'lan'
        for entry in msg.get('payload', {}).get('peers', []):
            sid = entry.get('self_id')
            if not sid or sid == identity.SELF_ID:
                continue
            self._upsert_peer(sid, entry.get('name', sid[:8]), entry.get('avatar'), hops=entry.get('hops', 0) + 1, next_hop=peer_id, link_type=link)

    def _sweep_loop(self):
        while self._running:
            time.sleep(GOSSIP_INTERVAL)
            now = time.time()
            direct = set(self.manager.neighbors().keys())
            removed = []
            with self._lock:
                for sid, e in list(self.peer_table.items()):
                    if sid in direct:
                        continue
                    if now - e['last_updated'] > PEER_TIMEOUT_MESH:
                        del self.peer_table[sid]
                        removed.append(sid)
            for sid in removed:
                incoming.put({'type': 'peer_leave', 'self_id': sid})

    def route_info(self, dest):
        with self._lock:
            e = self.peer_table.get(dest)
            if not e:
                return None
            return (e['next_hop'], e['hops'], e['link_type'])

    def neighbor_ip(self, dest):
        info = self.manager.neighbors().get(dest)
        if info and info.link_type == 'lan':
            return info.extra.get('ip')
        return None
