import os
import json
import tempfile
import customtkinter as ctk
BG_BASE = '#0E1116'
SURFACE_1 = '#161A21'
SURFACE_2 = '#1E232C'
SURFACE_3 = '#272D38'
SURFACE_FLOAT = '#2E3540'
BORDER_SUBTLE = '#2A313C'
ACCENT = '#5B8CFF'
ACCENT_HOVER = '#6E9BFF'
ACCENT_PRESS = '#477AF0'
ACCENT_SOFT = '#1C2740'
TEXT_PRIMARY = '#E8EBF0'
TEXT_SECONDARY = '#A4ADBC'
TEXT_MUTED = '#6B7484'
SUCCESS = '#3FB97F'
WARN = '#E0A33E'
DANGER = '#E5585B'
BLUETOOTH = '#3D8BFF'
HOP_BADGE_BG = '#23304A'
SP_1, SP_2, SP_3, SP_4, SP_5, SP_6 = (4, 8, 12, 16, 24, 32)
RADIUS_SM, RADIUS_MD, RADIUS_LG = (6, 10, 16)
RADIUS_BUBBLE, RADIUS_PILL = (14, 999)
_FONT_CACHE = {}

def font(size=14, weight='normal'):
    key = (size, weight)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = ctk.CTkFont(size=size, weight=weight)
    return _FONT_CACHE[key]

def FONT_H1():
    return font(20, 'bold')

def FONT_H2():
    return font(16, 'bold')

def FONT_BODY():
    return font(14, 'normal')

def FONT_META():
    return font(12, 'normal')

def FONT_MICRO():
    return font(11, 'bold')

def _base_theme():
    pkg = os.path.dirname(ctk.__file__)
    with open(os.path.join(pkg, 'assets', 'themes', 'blue.json')) as f:
        return json.load(f)

def _merge(base, override):
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _merge(base[k], v)
        else:
            base[k] = v

def init():
    ctk.set_appearance_mode('dark')
    try:
        theme = _base_theme()
    except (OSError, ValueError):
        ctk.set_default_color_theme('blue')
        return
    _merge(theme, {'CTk': {'fg_color': [BG_BASE, BG_BASE]}, 'CTkToplevel': {'fg_color': [BG_BASE, BG_BASE]}, 'CTkFrame': {'fg_color': [SURFACE_1, SURFACE_1], 'top_fg_color': [SURFACE_2, SURFACE_2], 'border_color': [BORDER_SUBTLE, BORDER_SUBTLE], 'corner_radius': RADIUS_MD, 'border_width': 0}, 'CTkButton': {'fg_color': [ACCENT, ACCENT], 'hover_color': [ACCENT_HOVER, ACCENT_HOVER], 'text_color': ['#FFFFFF', '#FFFFFF'], 'text_color_disabled': [TEXT_MUTED, TEXT_MUTED], 'border_color': [ACCENT, ACCENT], 'corner_radius': RADIUS_MD, 'border_width': 0}, 'CTkLabel': {'text_color': [TEXT_PRIMARY, TEXT_PRIMARY]}, 'CTkEntry': {'fg_color': [SURFACE_3, SURFACE_3], 'border_color': [BORDER_SUBTLE, BORDER_SUBTLE], 'text_color': [TEXT_PRIMARY, TEXT_PRIMARY], 'placeholder_text_color': [TEXT_MUTED, TEXT_MUTED], 'corner_radius': RADIUS_MD, 'border_width': 1}, 'CTkScrollableFrame': {'label_fg_color': [SURFACE_2, SURFACE_2]}, 'CTkSegmentedButton': {'fg_color': [SURFACE_3, SURFACE_3], 'selected_color': [ACCENT, ACCENT], 'selected_hover_color': [ACCENT_HOVER, ACCENT_HOVER], 'unselected_color': [SURFACE_3, SURFACE_3], 'unselected_hover_color': [SURFACE_FLOAT, SURFACE_FLOAT], 'text_color': ['#FFFFFF', '#FFFFFF'], 'text_color_disabled': [TEXT_MUTED, TEXT_MUTED]}, 'CTkOptionMenu': {'fg_color': [SURFACE_3, SURFACE_3], 'button_color': [ACCENT, ACCENT], 'button_hover_color': [ACCENT_HOVER, ACCENT_HOVER], 'text_color': [TEXT_PRIMARY, TEXT_PRIMARY]}})
    path = os.path.join(tempfile.gettempdir(), 'netpigeon_theme.json')
    try:
        with open(path, 'w') as f:
            json.dump(theme, f)
        ctk.set_default_color_theme(path)
    except OSError:
        ctk.set_default_color_theme('blue')

def make_card(parent, **kw):
    kw.setdefault('fg_color', SURFACE_2)
    kw.setdefault('corner_radius', RADIUS_LG)
    return ctk.CTkFrame(parent, **kw)

def primary_button(parent, text, command, **kw):
    kw.setdefault('height', 38)
    kw.setdefault('corner_radius', RADIUS_MD)
    kw.setdefault('font', FONT_BODY())
    return ctk.CTkButton(parent, text=text, command=command, **kw)

def ghost_button(parent, text, command, **kw):
    kw.setdefault('height', 36)
    kw.setdefault('anchor', 'w')
    kw.setdefault('corner_radius', RADIUS_MD)
    kw.setdefault('fg_color', 'transparent')
    kw.setdefault('hover_color', SURFACE_3)
    kw.setdefault('text_color', TEXT_PRIMARY)
    kw.setdefault('font', FONT_BODY())
    return ctk.CTkButton(parent, text=text, command=command, **kw)

def icon_button(parent, glyph, command, size=36, **kw):
    kw.setdefault('width', size)
    kw.setdefault('height', size)
    kw.setdefault('corner_radius', RADIUS_MD)
    kw.setdefault('fg_color', 'transparent')
    kw.setdefault('hover_color', SURFACE_3)
    kw.setdefault('text_color', TEXT_SECONDARY)
    kw.setdefault('font', font(18))
    return ctk.CTkButton(parent, text=glyph, command=command, **kw)

def divider(parent, **kw):
    kw.setdefault('height', 1)
    kw.setdefault('fg_color', BORDER_SUBTLE)
    kw.setdefault('corner_radius', 0)
    return ctk.CTkFrame(parent, **kw)

def hex_to_rgb(h):
    h = h.lstrip('#')
    return tuple((int(h[i:i + 2], 16) for i in (0, 2, 4)))
