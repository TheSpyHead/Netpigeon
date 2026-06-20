import customtkinter as ctk
from ui import theme as T
from ui.components.basics import Avatar, StatusDot, HopBadge
ROW_H = 52

class PeerRow(ctk.CTkFrame):

    def __init__(self, parent, chat_id, name, on_select, avatar=None, status='offline', hops=1, link_type='lan', special=False, unread=False, **kw):
        kw.setdefault('fg_color', 'transparent')
        kw.setdefault('corner_radius', T.RADIUS_MD)
        kw.setdefault('height', ROW_H)
        super().__init__(parent, **kw)
        self.grid_propagate(False)
        self.chat_id = chat_id
        self._on_select = on_select
        self._selected = False
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=0)
        self.grid_columnconfigure(2, weight=1)
        self.grid_columnconfigure(3, weight=0)
        self.grid_rowconfigure(0, weight=1)
        self._edge = ctk.CTkFrame(self, width=3, fg_color='transparent', corner_radius=0)
        self._edge.grid(row=0, column=0, sticky='ns', padx=(0, T.SP_2), pady=T.SP_1)
        if special:
            self.avatar = ctk.CTkLabel(self, text='#', font=T.font(18), text_color=T.ACCENT, width=36, height=36)
        else:
            self.avatar = Avatar(self, name=name, avatar=avatar, size=36)
        self.avatar.grid(row=0, column=1, padx=(0, T.SP_2))
        text = ctk.CTkFrame(self, fg_color='transparent')
        text.grid(row=0, column=2, sticky='ew')
        text.grid_columnconfigure(0, weight=1)
        self.name_lbl = ctk.CTkLabel(text, text=name, font=T.FONT_BODY(), text_color=T.TEXT_PRIMARY, anchor='w')
        self.name_lbl.grid(row=0, column=0, sticky='ew')
        self.sub_lbl = ctk.CTkLabel(text, text='', font=T.FONT_META(), text_color=T.TEXT_MUTED, anchor='w')
        right = ctk.CTkFrame(self, width=0, fg_color='transparent')
        right.grid(row=0, column=3, sticky='e', padx=(T.SP_2, T.SP_2))
        self.unread_dot = ctk.CTkLabel(right, text='●', font=T.font(12), text_color=T.ACCENT, width=12)
        self.dot = None
        self.hop = None
        if not special:
            self.dot = StatusDot(right, status=status, bg=T.SURFACE_1)
            self.dot.pack(side='right', padx=(T.SP_2, 0))
            self.hop = HopBadge(right, hops=hops)
            if hops and hops > 1:
                self.hop.pack(side='right')
        if unread:
            self.unread_dot.pack(side='right', padx=(0, T.SP_1))
        for w in (self, self.avatar, text, self.name_lbl):
            w.bind('<Button-1>', lambda e: self._on_select(self.chat_id))
        self.bind('<Enter>', self._hover_on)
        self.bind('<Leave>', self._hover_off)
        self._apply_unread(unread)

    def _apply_unread(self, unread):
        self.name_lbl.configure(font=T.font(14, 'bold') if unread else T.FONT_BODY(),
                                text_color=T.TEXT_PRIMARY)

    def _hover_on(self, _e=None):
        if not self._selected:
            self.configure(fg_color=T.SURFACE_2)

    def _hover_off(self, _e=None):
        if not self._selected:
            self.configure(fg_color='transparent')

    def set_selected(self, on):
        self._selected = on
        self.configure(fg_color=T.ACCENT_SOFT if on else 'transparent')
        self._edge.configure(fg_color=T.ACCENT if on else 'transparent')

    def set_subtitle(self, text):
        if text:
            self.sub_lbl.grid(row=1, column=0, sticky='ew')
            self.sub_lbl.configure(text=text)
        else:
            self.sub_lbl.grid_forget()

    def update_meta(self, status=None, hops=None, link_type=None):
        if status and self.dot:
            self.dot.set(status)
        if hops is not None and self.hop:
            self.hop.set(hops)
            if hops > 1:
                self.hop.pack(side='right')
            else:
                self.hop.pack_forget()
