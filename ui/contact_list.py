import customtkinter as ctk
from core.config import APP_NAME
from ui import theme as T
from ui.avatars import avatar_image
from ui.components import PeerRow

class ContactList(ctk.CTkFrame):

    def __init__(self, parent, on_select, on_profile=None, on_add_peer=None, my_ip=''):
        super().__init__(parent, width=260, corner_radius=0, fg_color=T.SURFACE_1)
        self.grid_propagate(False)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.on_select = on_select
        self.on_profile = on_profile
        self.on_add_peer = on_add_peer
        self.my_ip = my_ip
        self.my_name = 'You'
        self.my_avatar = None
        self.peer_data = {}
        self.rows = {}
        self.unread = set()
        self.selected = 'Public'
        self._filter = ''
        header = ctk.CTkFrame(self, fg_color='transparent')
        header.grid(row=0, column=0, sticky='ew', padx=T.SP_4, pady=(T.SP_4, T.SP_2))
        ctk.CTkLabel(header, text=f'🕊  {APP_NAME}', font=T.FONT_H2(), text_color=T.TEXT_PRIMARY).pack(anchor='w')
        self.search = ctk.CTkEntry(self, placeholder_text='Search…', height=34)
        self.search.grid(row=1, column=0, sticky='ew', padx=T.SP_3, pady=(0, T.SP_2))
        self.search.bind('<KeyRelease>', self._on_search)
        self.scroll = ctk.CTkScrollableFrame(self, fg_color='transparent')
        self.scroll.grid(row=2, column=0, sticky='nsew', padx=T.SP_2, pady=0)
        self.scroll.grid_columnconfigure(0, weight=1)
        self.add_btn = T.ghost_button(self, '＋  Add peer by IP', self._on_add_peer_click)
        self.add_btn.grid(row=3, column=0, sticky='ew', padx=T.SP_2, pady=(T.SP_1, T.SP_1))
        T.divider(self).grid(row=4, column=0, sticky='ew', padx=T.SP_3)
        footer = ctk.CTkFrame(self, fg_color='transparent')
        footer.grid(row=5, column=0, sticky='ew', padx=T.SP_3, pady=T.SP_2)
        footer.grid_columnconfigure(1, weight=1)
        self.my_avatar_lbl = ctk.CTkLabel(footer, text='', image=avatar_image(self.my_name, 36), width=36, height=36)
        self.my_avatar_lbl.grid(row=0, column=0, padx=(T.SP_1, T.SP_2))
        self.profile_lbl = ctk.CTkLabel(footer, text=self.my_name, font=T.FONT_BODY(), text_color=T.TEXT_PRIMARY, anchor='w')
        self.profile_lbl.grid(row=0, column=1, sticky='w')
        T.icon_button(footer, '⚙', self._on_profile_click).grid(row=0, column=2)
        self._rebuild()

    def upsert_peer(self, chat_id, name, avatar=None, hops=1, status='online', link_type='lan'):
        self.peer_data[chat_id] = {'name': name, 'avatar': avatar, 'hops': hops, 'status': status, 'link_type': link_type}
        self._rebuild()

    def remove_peer(self, chat_id):
        if chat_id in self.peer_data:
            del self.peer_data[chat_id]
            self._rebuild()

    def update_profile(self, name, avatar=None):
        self.my_name = name
        self.my_avatar = avatar
        self.profile_lbl.configure(text=name)
        self.my_avatar_lbl.configure(image=avatar_image(name, 36))

    def set_selected(self, chat_id):
        self.selected = chat_id
        for cid, row in self.rows.items():
            row.set_selected(cid == chat_id)

    def mark_unread(self, chat_id):
        if chat_id not in self.unread:
            self.unread.add(chat_id)
            self._rebuild()

    def clear_unread(self, chat_id):
        if chat_id in self.unread:
            self.unread.discard(chat_id)
            self._rebuild()

    def display_name(self, chat_id):
        if chat_id == 'Public':
            return 'Public'
        d = self.peer_data.get(chat_id)
        return d['name'] if d else chat_id[:8]

    def _on_search(self, _e=None):
        self._filter = self.search.get().strip().lower()
        self._rebuild()

    def _section(self, text):
        ctk.CTkLabel(self.scroll, text=text, font=T.FONT_MICRO(), text_color=T.TEXT_MUTED, anchor='w').grid(sticky='ew', padx=T.SP_3, pady=(T.SP_3, T.SP_1))

    def _add_row(self, chat_id, name, **kw):
        kw['unread'] = chat_id in self.unread and chat_id != self.selected
        row = PeerRow(self.scroll, chat_id, name, self.on_select, **kw)
        row.grid(sticky='ew', padx=T.SP_1, pady=1)
        row.set_selected(chat_id == self.selected)
        self.rows[chat_id] = row

    def _rebuild(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        self.rows.clear()
        f = self._filter
        if not f or 'public' in f:
            self._add_row('Public', 'Public', special=True)
        items = [(cid, d) for cid, d in self.peer_data.items() if not f or f in d['name'].lower()]
        neighbors = [(c, d) for c, d in items if d['hops'] <= 1]
        far = [(c, d) for c, d in items if d['hops'] > 1]
        if neighbors:
            self._section('NEIGHBORS')
            for cid, d in sorted(neighbors, key=lambda x: x[1]['name'].lower()):
                self._add_row(cid, d['name'], avatar=d['avatar'], status=d['status'], hops=d['hops'], link_type=d['link_type'])
        if far:
            self._section('MESH PEERS')
            for cid, d in sorted(far, key=lambda x: x[1]['hops']):
                self._add_row(cid, d['name'], avatar=d['avatar'], status=d['status'], hops=d['hops'], link_type=d['link_type'])

    def _on_profile_click(self):
        if self.on_profile:
            self.on_profile()

    def _on_add_peer_click(self):
        if not self.on_add_peer:
            return
        dialog = ctk.CTkInputDialog(text=f"Your IP: {self.my_ip}\n\nEnter the peer's IP address:", title='Add peer by IP')
        ip = dialog.get_input()
        if ip and ip.strip():
            self.on_add_peer(ip.strip())
