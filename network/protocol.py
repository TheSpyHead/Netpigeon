import json
import uuid
import time
from core.config import TTL

def make_message(msg_type, from_id, to, payload):
    return json.dumps({'id': str(uuid.uuid4()), 'type': msg_type, 'from': from_id, 'to': to, 'payload': payload, 'ttl': TTL, 'hops': 0, 'timestamp': time.time()}, ensure_ascii=False)
make_chat = lambda from_id, to, text: make_message('chat', from_id, to, {'text': text})
make_broadcast = lambda from_id, text: make_message('chat', from_id, 'broadcast', {'text': text})

def make_gossip(from_id, entries):
    return make_message('gossip', from_id, 'broadcast', {'peers': entries})
