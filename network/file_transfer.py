import socket
import threading
import hashlib
import os
import json
from core.config import FILE_PORT, CHUNK_SIZE
from core.events import incoming

def _download_dir():
    base = os.path.join(os.path.expanduser('~'), 'Downloads')
    if not os.path.isdir(base):
        base = os.path.expanduser('~')
    target = os.path.join(base, 'Netpigeon')
    os.makedirs(target, exist_ok=True)
    return target

def _unique_path(directory, filename):
    path = os.path.join(directory, filename)
    if not os.path.exists(path):
        return path
    stem, ext = os.path.splitext(filename)
    n = 1
    while True:
        candidate = os.path.join(directory, f'{stem} ({n}){ext}')
        if not os.path.exists(candidate):
            return candidate
        n += 1

def compute_hash(filepath):
    hasher = hashlib.sha256()
    with open(filepath, 'rb') as f:
        while True:
            chunk = f.read(CHUNK_SIZE)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()

def send_file(ip, filepath, to_name, from_name, from_id=None):
    filename = os.path.basename(filepath)
    filesize = os.path.getsize(filepath)
    filehash = compute_hash(filepath)
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((ip, FILE_PORT))
    header = json.dumps({'type': 'file_start', 'from': from_name, 'from_id': from_id, 'to': to_name, 'filename': filename, 'size': filesize, 'hash': filehash}).encode()
    sock.sendall(header + b'\n')
    chunk_num = 0
    with open(filepath, 'rb') as f:
        while True:
            chunk = f.read(CHUNK_SIZE)
            if not chunk:
                break
            packet = json.dumps({'type': 'file_chunk', 'chunk_num': chunk_num, 'data': chunk.hex()}).encode()
            sock.sendall(packet + b'\n')
            chunk_num += 1
    end = json.dumps({'type': 'file_end'}).encode()
    sock.sendall(end + b'\n')
    sock.close()

def receive_file(conn):
    buffer = b''
    filename = None
    expected_hash = None
    from_name = None
    from_id = None
    save_path = None
    f = None
    try:
        while True:
            chunk = conn.recv(4096)
            if not chunk:
                break
            buffer += chunk
            while b'\n' in buffer:
                line, buffer = buffer.split(b'\n', 1)
                if not line:
                    continue
                msg = json.loads(line.decode())
                if msg['type'] == 'file_start':
                    filename = os.path.basename(msg['filename'])
                    expected_hash = msg['hash']
                    from_name = msg.get('from', '?')
                    from_id = msg.get('from_id')
                    save_path = _unique_path(_download_dir(), filename)
                    f = open(save_path, 'wb')
                elif msg['type'] == 'file_chunk':
                    f.write(bytes.fromhex(msg['data']))
                elif msg['type'] == 'file_end':
                    f.close()
                    status = 'ok' if compute_hash(save_path) == expected_hash else 'corrupted'
                    incoming.put({'type': 'file_received', 'filename': filename, 'path': save_path, 'from': from_name, 'from_id': from_id, 'status': status})
                    return
    finally:
        if f and (not f.closed):
            f.close()
        conn.close()

def listen():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind(('', FILE_PORT))
    except OSError:
        incoming.put({'type': 'net_error', 'port': FILE_PORT, 'what': 'file transfer'})
        return
    sock.listen(5)
    while True:
        conn, addr = sock.accept()
        threading.Thread(target=receive_file, args=(conn,), daemon=True).start()

def start():
    threading.Thread(target=listen, daemon=True).start()
