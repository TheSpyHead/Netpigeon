import tkinter as tk
import customtkinter as ctk
from ui import theme as T
from ui.avatars import avatar_image

class Avatar(ctk.CTkLabel):

    def __init__(self, parent, name='?', avatar=None, size=40, **kw):
        self._size = size
        if isinstance(avatar, str) and avatar and (len(avatar) <= 2) and (not avatar.isalnum()):
            super().__init__(parent, text=avatar, image=None, font=T.font(int(size * 0.6)), width=size, height=size, **kw)
        else:
            img = avatar_image(name, size)
            super().__init__(parent, text='', image=img, width=size, height=size, **kw)

    def update_for(self, name, avatar=None):
        if isinstance(avatar, str) and avatar and (len(avatar) <= 2) and (not avatar.isalnum()):
            self.configure(text=avatar, image=None, font=T.font(int(self._size * 0.6)))
        else:
            self.configure(text='', image=avatar_image(name, self._size))

class StatusDot(ctk.CTkCanvas):
    _COLORS = {'online': T.SUCCESS, 'multihop': T.WARN, 'offline': T.TEXT_MUTED}

    def __init__(self, parent, status='offline', d=10, bg=None):
        bg = bg or T.SURFACE_1
        super().__init__(parent, width=d, height=d, highlightthickness=0, bg=bg)
        self._d = d
        self.set(status)

    def set(self, status):
        self.delete('all')
        color = self._COLORS.get(status, T.TEXT_MUTED)
        self.create_oval(1, 1, self._d - 1, self._d - 1, fill=color, outline='')

class HopBadge(ctk.CTkLabel):

    def __init__(self, parent, hops=1, **kw):
        super().__init__(parent, text=f'⟿{hops}', font=T.FONT_MICRO(), fg_color=T.HOP_BADGE_BG, text_color=T.TEXT_SECONDARY, corner_radius=T.RADIUS_SM, padx=6, pady=1, **kw)

    def set(self, hops):
        self.configure(text=f'⟿{hops}')

class SignalBars(ctk.CTkCanvas):

    def __init__(self, parent, level=4, bg=None):
        bg = bg or T.SURFACE_2
        super().__init__(parent, width=22, height=14, highlightthickness=0, bg=bg)
        self.set(level)

    def set(self, level):
        self.delete('all')
        color = T.SUCCESS if level >= 3 else T.WARN if level == 2 else T.DANGER
        for i in range(4):
            h = 4 + i * 3
            x = i * 5 + 1
            fill = color if i < level else T.SURFACE_3
            self.create_rectangle(x, 14 - h, x + 3, 13, fill=fill, outline='')

class TransportTag(ctk.CTkLabel):

    def __init__(self, parent, link_type='lan', **kw):
        super().__init__(parent, font=T.FONT_MICRO(), corner_radius=T.RADIUS_SM, padx=6, pady=1, **kw)
        self.set(link_type)

    def set(self, link_type):
        if link_type == 'ble':
            self.configure(text='BT', fg_color=T.BLUETOOTH, text_color='#FFFFFF')
        else:
            self.configure(text='LAN', fg_color=T.SURFACE_3, text_color=T.TEXT_SECONDARY)

class StatusPill(ctk.CTkButton):

    def __init__(self, parent, command=None, **kw):
        super().__init__(parent, text='● offline', command=command, font=T.FONT_META(), height=28, corner_radius=T.RADIUS_PILL, fg_color=T.SURFACE_3, hover_color=T.SURFACE_FLOAT, text_color=T.TEXT_SECONDARY, **kw)

    def update_summary(self, label, neighbors, peers, connected=True):
        dot = '●' if connected else '○'
        color = T.SUCCESS if connected and neighbors else T.WARN if connected else T.DANGER
        self.configure(text=f'{dot} via {label}   {neighbors} neighbors · {peers} peers', text_color=color)

class EmptyState(ctk.CTkFrame):

    def __init__(self, parent, glyph='🕊', title='', subtitle='', **kw):
        kw.setdefault('fg_color', 'transparent')
        super().__init__(parent, **kw)
        ctk.CTkLabel(self, text=glyph, font=T.font(40)).pack(pady=(0, T.SP_3))
        ctk.CTkLabel(self, text=title, font=T.FONT_H2(), text_color=T.TEXT_PRIMARY).pack()
        if subtitle:
            ctk.CTkLabel(self, text=subtitle, font=T.FONT_META(), text_color=T.TEXT_MUTED, wraplength=320).pack(pady=(T.SP_1, 0))
