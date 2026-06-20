from queue import Queue
incoming = Queue()
outgoing = Queue()
control = Queue()
MSG_CHAT = 'chat'
MSG_FILE_START = 'file_start'
MSG_FILE_CHUNK = 'file_chunk'
MSG_FILE_END = 'file_end'
MSG_PEER_JOIN = 'peer_join'
MSG_PEER_LEAVE = 'peer_leave'
MSG_PEER_UPDATE = 'peer_update'
MSG_BEACON = 'beacon'
MSG_FILE_RECEIVED = 'file_received'
MSG_GOSSIP = 'gossip'
MSG_TRANSPORT_CHANGED = 'transport_changed'
