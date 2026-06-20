import os
import json
_DIR = os.path.join(os.path.expanduser('~'), '.netpigeon')
_PATH = os.path.join(_DIR, 'config.json')
_DEFAULTS = {'name': '', 'avatar': None, 'transport': 'lan', 'onboarded': False}

def load():
    data = dict(_DEFAULTS)
    try:
        with open(_PATH) as f:
            data.update(json.load(f))
    except (OSError, ValueError):
        pass
    return data

def save(**kw):
    data = load()
    data.update(kw)
    try:
        os.makedirs(_DIR, exist_ok=True)
        with open(_PATH, 'w') as f:
            json.dump(data, f, indent=2)
    except OSError:
        pass
    return data
