import customtkinter as ctk
from ui import theme as T
from ui.components import StatusDot, HopBadge, SignalBars, TopologyCanvas

class NetworkPanel(ctk.CTkFrame):

    def __init__(self, parent, on_host=None, on_join=None, on_router=None, on_stop_router=None, on_bluetooth_help=None, on_select=None, on_create_hotspot=None):
        super().__init__(parent, width=300, corner_radius=0, fg_color=T.SURFACE_1)
        self.grid_propagate(False)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(5, weight=1)
        self.on_host = on_host
        self.on_join = on_join
        self.on_router = on_router
        self.on_stop_router = on_stop_router
        self.on_bluetooth_help = on_bluetooth_help
        self.on_select = on_select
        self.on_create_hotspot = on_create_hotspot

        ctk.CTkLabel(self, text='Network', font=T.FONT_H2(), text_color=T.TEXT_PRIMARY, anchor='w').grid(row=0, column=0, sticky='ew', padx=T.SP_4, pady=(T.SP_4, T.SP_2))

        conn = T.make_card(self)
        conn.grid(row=1, column=0, sticky='ew', padx=T.SP_3, pady=(0, T.SP_2))
        conn.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkLabel(conn, text='CONNECTION', font=T.FONT_MICRO(), text_color=T.TEXT_MUTED, anchor='w').grid(row=0, column=0, columnspan=2, sticky='ew', padx=T.SP_3, pady=(T.SP_2, 0))
        T.primary_button(conn, '⬡  Host', self._on_host).grid(row=1, column=0, sticky='ew', padx=(T.SP_3, T.SP_1), pady=T.SP_2)
        T.primary_button(conn, '⇲  Join', self._on_join, fg_color=T.SURFACE_3, hover_color=T.SURFACE_FLOAT).grid(row=1, column=1, sticky='ew', padx=(T.SP_1, T.SP_3), pady=T.SP_2)
        self.router_btn = T.primary_button(conn, '◇  Local Router', self._on_router, fg_color=T.WARN, hover_color='#F0B44C')
        self.router_btn.grid(row=2, column=0, columnspan=2, sticky='ew', padx=T.SP_3, pady=(0, T.SP_2))
        T.ghost_button(conn, '✦  Connect over Bluetooth', self._on_bluetooth).grid(row=3, column=0, columnspan=2, sticky='ew', padx=T.SP_2, pady=(0, T.SP_1))
        T.ghost_button(conn, '📶  No router? Wi-Fi setup help', self._on_hotspot).grid(row=4, column=0, columnspan=2, sticky='ew', padx=T.SP_2, pady=(0, T.SP_2))

        self.router_card = T.make_card(self, fg_color=T.ACCENT_SOFT)
        self.router_card.grid(row=2, column=0, sticky='ew', padx=T.SP_3, pady=(0, T.SP_2))
        self.router_card.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkLabel(self.router_card, text='LOCAL ROUTER', font=T.FONT_MICRO(), text_color=T.WARN, anchor='w').grid(row=0, column=0, columnspan=2, sticky='ew', padx=T.SP_3, pady=(T.SP_2, 0))
        self.router_status = ctk.CTkLabel(self.router_card, text='Off', font=T.FONT_BODY(), text_color=T.TEXT_PRIMARY, anchor='w')
        self.router_status.grid(row=1, column=0, columnspan=2, sticky='ew', padx=T.SP_3, pady=(T.SP_1, 0))
        ctk.CTkLabel(self.router_card, text='IP', font=T.FONT_MICRO(), text_color=T.TEXT_MUTED, anchor='w').grid(row=2, column=0, sticky='ew', padx=T.SP_3, pady=(T.SP_2, 0))
        ctk.CTkLabel(self.router_card, text='PORT', font=T.FONT_MICRO(), text_color=T.TEXT_MUTED, anchor='w').grid(row=2, column=1, sticky='ew', padx=T.SP_3, pady=(T.SP_2, 0))
        self.router_ip = ctk.CTkLabel(self.router_card, text='-', font=T.FONT_BODY(), text_color=T.TEXT_PRIMARY, anchor='w')
        self.router_ip.grid(row=3, column=0, sticky='ew', padx=T.SP_3)
        self.router_port = ctk.CTkLabel(self.router_card, text='-', font=T.FONT_BODY(), text_color=T.TEXT_PRIMARY, anchor='w')
        self.router_port.grid(row=3, column=1, sticky='ew', padx=T.SP_3)
        ctk.CTkLabel(self.router_card, text='JOIN ADDRESSES', font=T.FONT_MICRO(), text_color=T.TEXT_MUTED, anchor='w').grid(row=4, column=0, columnspan=2, sticky='ew', padx=T.SP_3, pady=(T.SP_2, 0))
        self.router_addresses = ctk.CTkLabel(self.router_card, text='', font=T.FONT_META(), text_color=T.TEXT_SECONDARY, anchor='w', justify='left', wraplength=250)
        self.router_addresses.grid(row=5, column=0, columnspan=2, sticky='ew', padx=T.SP_3, pady=(T.SP_1, T.SP_2))
        self.stop_router_btn = T.primary_button(self.router_card, 'Stop Router', self._on_stop_router, fg_color=T.DANGER, hover_color='#F06A6D')
        self.stop_router_btn.grid(row=6, column=0, columnspan=2, sticky='ew', padx=T.SP_3, pady=(0, T.SP_3))
        self.router_card.grid_remove()

        topo_card = T.make_card(self)
        topo_card.grid(row=3, column=0, sticky='ew', padx=T.SP_3, pady=T.SP_2)
        self.topology_title = ctk.CTkLabel(topo_card, text='Connection map', font=T.FONT_MICRO(), text_color=T.TEXT_MUTED, anchor='w')
        self.topology_title.pack(fill='x', padx=T.SP_3, pady=(T.SP_2, 0))
        self.topology = TopologyCanvas(topo_card, on_select=self._select, height=220)
        self.topology.pack(fill='both', expand=True, padx=T.SP_2, pady=T.SP_2)

        self.lists = ctk.CTkScrollableFrame(self, fg_color='transparent')
        self.lists.grid(row=5, column=0, sticky='nsew', padx=T.SP_2, pady=T.SP_2)
        self.lists.grid_columnconfigure(0, weight=1)

    def _on_host(self):
        if self.on_host:
            self.on_host()

    def _on_join(self):
        if not self.on_join:
            return
        dialog = ctk.CTkInputDialog(text="Enter the host address (IP or IP:port):", title='Join by address')
        ip = dialog.get_input()
        if ip and ip.strip():
            self.on_join(ip.strip())

    def _on_router(self):
        if self.on_router:
            self.on_router()

    def _on_stop_router(self):
        if self.on_stop_router:
            self.on_stop_router()

    def _on_bluetooth(self):
        if self.on_bluetooth_help:
            self.on_bluetooth_help()

    def _on_hotspot(self):
        if self.on_create_hotspot:
            self.on_create_hotspot()

    def _select(self, chat_id):
        if self.on_select:
            self.on_select(chat_id)

    def update(self, peers, my_name='You', router_mode=False, router_addresses=None):
        self.topology.render(peers, my_name, router_mode=router_mode)
        if router_mode:
            neighbors = len([p for p in peers if p.get('hops', 9) <= 1])
            self.router_status.configure(text=f'Routing for {neighbors} direct client(s)')
            self.topology_title.configure(text='Router connection map')
            addresses = router_addresses or []
            host, port = self._split_address(addresses[0] if addresses else '')
            self.router_ip.configure(text=host or '-')
            self.router_port.configure(text=port or '-')
            shown = '\n'.join(addresses[:3])
            if len(addresses) > 3:
                shown += f'\n+ {len(addresses) - 3} more'
            self.router_addresses.configure(text=shown or 'Click Host to show join addresses.')
            self.router_btn.configure(text='◇  Router Running', fg_color=T.SUCCESS, hover_color=T.SUCCESS)
            self.router_card.grid()
        else:
            self.router_btn.configure(text='◇  Local Router', fg_color=T.WARN, hover_color='#F0B44C')
            self.topology_title.configure(text='Connection map')
            self.router_card.grid_remove()
        for w in self.lists.winfo_children():
            w.destroy()
        neighbors = [p for p in peers if p.get('hops', 9) <= 1]
        far = [p for p in peers if p.get('hops', 9) > 1]
        if neighbors:
            self._section(f'Neighbors ({len(neighbors)})')
            for p in neighbors:
                self._peer_row(p, neighbor=True)
        if far:
            self._section(f'Mesh peers ({len(far)})')
            for p in far:
                self._peer_row(p, neighbor=False)
        if not peers:
            ctk.CTkLabel(self.lists, text='No peers yet — Host or Join to connect.', font=T.FONT_META(), text_color=T.TEXT_MUTED, wraplength=260).grid(pady=T.SP_3)

    def _section(self, text):
        ctk.CTkLabel(self.lists, text=text, font=T.FONT_MICRO(), text_color=T.TEXT_MUTED, anchor='w').grid(sticky='ew', padx=T.SP_3, pady=(T.SP_3, T.SP_1))

    def _peer_row(self, p, neighbor):
        row = ctk.CTkFrame(self.lists, fg_color='transparent')
        row.grid(sticky='ew', padx=T.SP_2, pady=1)
        row.grid_columnconfigure(1, weight=1)
        status = p.get('status', 'online')
        StatusDot(row, status=status, bg=T.SURFACE_1).grid(row=0, column=0, padx=(T.SP_2, T.SP_2))
        ctk.CTkLabel(row, text=p.get('name', '?'), font=T.FONT_BODY(), text_color=T.TEXT_PRIMARY, anchor='w').grid(row=0, column=1, sticky='w')
        if neighbor:
            SignalBars(row, level=4, bg=T.SURFACE_1).grid(row=0, column=3, padx=T.SP_2)
        else:
            HopBadge(row, hops=p.get('hops', 2)).grid(row=0, column=3, padx=T.SP_2)

    def _split_address(self, address):
        if not address:
            return ('', '')
        host, sep, port = address.rpartition(':')
        if sep and port.isdigit():
            return (host, port)
        return (address, '')
