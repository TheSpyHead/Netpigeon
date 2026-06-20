import uuid
SELF_ID = uuid.uuid4().hex
_identity = {'name': 'You', 'avatar': None}

def set_identity(name, avatar):
    if name:
        _identity['name'] = name
    _identity['avatar'] = avatar

def get_name():
    return _identity['name']

def get_avatar():
    return _identity['avatar']
