import json
import time
import threading
import customtkinter as ctk
from core.config import APP_NAME, TCP_PORT
from core import identity, settings
from core.events import incoming, outgoing
from ui import theme as T
T.init()
from ui.contact_list import ContactList
from ui.chat_view import ChatView
from ui.network_panel import NetworkPanel
from ui.settings_view import SettingsView
from ui.onboarding import Onboarding
from ui.toast import ToastManager
from ui.components import StatusPill
from network.discovery import _local_ips
from network.transport.lan import LanTransport
from network.transport.manager import TransportManager
from network.mesh import Mesh
from network import file_transfer
from network.protocol import make_chat, make_broadcast
from network.link import hotspot
from network import mdns

class NetpigeonApp(ctk.CTk):

    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry('1180x700')
        self.minsize(860, 540)
        self.settings = settings.load()
        self.my_ip = next(iter(_local_ips()), 'unknown')
        self.peers = {}
        self.active_chat = 'Public'
        self.mesh = None
        self.manager = None
        self.router_mode = False
        self._inspector_visible = True
        self._build_shell()
        self.toasts = ToastManager(self)
        if not self.settings.get('onboarded'):
            self.withdraw()
            self.after(120, lambda: Onboarding(self, self._finish_onboarding))
        else:
            identity.set_identity(self.settings.get('name') or 'You', self.settings.get('avatar'))
            self._post_identity()

    def _finish_onboarding(self, name):
        identity.set_identity(name, None)
        settings.save(name=name, onboarded=True)
        self.settings = settings.load()
        self.deiconify()
        self._post_identity()

    def _post_identity(self):
        self.my_name = identity.get_name()
        self.contact_list.update_profile(self.my_name, identity.get_avatar())
        self.contact_list.my_ip = self.my_ip
        self._switch_chat('Public')
        self._start_network()
        self._update_pill()
        self.after(100, self._poll_incoming)

    def _start_network(self):
        self.manager = TransportManager([LanTransport()])
        self.mesh = Mesh(self.manager)
        self.mesh.start()
        file_transfer.start()
        self._start_mdns()

    def _start_mdns(self):
        from core import identity
        from core.config import TCP_PORT
        port = self.manager.listen_port() if self.manager else None
        started = mdns.start(
            self_id=identity.SELF_ID,
            name=identity.get_name(),
            port=port or TCP_PORT,
            on_peer=self._on_mdns_peer,
            on_self=self._on_mdns_self,
        )
        if not started:
            # Node.js not found — silent degradation, manual Join still works
            pass

    def _on_mdns_self(self, ips):
        # Refresh displayed IP with the most useful one from the daemon
        if ips:
            self.my_ip = ips[0]
            self.contact_list.my_ip = self.my_ip

    def _on_mdns_peer(self, ip, port, name, peer_id):
        # Auto-connect to every discovered peer (same as clicking Join by IP)
        if self.manager:
            self.manager.add_manual_target(f'{ip}:{port}')

    def _build_shell(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(1, weight=1)
        bar = ctk.CTkFrame(self, fg_color=T.SURFACE_2, corner_radius=0, height=52)
        bar.grid(row=0, column=0, columnspan=3, sticky='ew')
        bar.grid_propagate(False)
        bar.grid_columnconfigure(2, weight=1)
        T.icon_button(bar, '☰', self._toggle_rail).grid(row=0, column=0, padx=(T.SP_2, 0), pady=T.SP_2)
        ctk.CTkLabel(bar, text=f'🕊  {APP_NAME}', font=T.FONT_H2(), text_color=T.TEXT_PRIMARY).grid(row=0, column=1, padx=T.SP_2)
        self.pill = StatusPill(bar, command=self._toggle_inspector)
        self.pill.grid(row=0, column=2, padx=T.SP_3)
        T.icon_button(bar, '⚙', self._open_settings).grid(row=0, column=3, padx=T.SP_1, pady=T.SP_2)
        T.icon_button(bar, '◧', self._toggle_inspector).grid(row=0, column=4, padx=(0, T.SP_2), pady=T.SP_2)
        self.contact_list = ContactList(self, on_select=self._switch_chat, on_profile=self._open_settings, on_add_peer=self._add_peer, my_ip=self.my_ip)
        self.contact_list.grid(row=1, column=0, sticky='nsew')
        self.chat_view = ChatView(self, on_send=self._send, on_file=self._send_file)
        self.chat_view.grid(row=1, column=1, sticky='nsew')
        self.network_panel = NetworkPanel(self, on_host=self._show_host_info, on_join=self._add_peer, on_router=self._start_local_router, on_stop_router=self._stop_local_router, on_bluetooth_help=self._show_bluetooth_help, on_select=self._switch_chat, on_create_hotspot=self._create_hotspot)
        self.network_panel.grid(row=1, column=2, sticky='nsew')

    def _toggle_rail(self):
        if self.contact_list.winfo_viewable():
            self.contact_list.grid_remove()
        else:
            self.contact_list.grid()

    def _toggle_inspector(self):
        if self._inspector_visible:
            self.network_panel.grid_remove()
        else:
            self.network_panel.grid()
        self._inspector_visible = not self._inspector_visible

    def _switch_chat(self, chat_id):
        self.active_chat = chat_id
        is_public = chat_id == 'Public'
        title = 'Public' if is_public else self.contact_list.display_name(chat_id)
        self.chat_view.set_active(chat_id, title, is_public=is_public)
        self.contact_list.set_selected(chat_id)
        self.contact_list.clear_unread(chat_id)
        if not is_public and chat_id in self.peers:
            p = self.peers[chat_id]
            self.chat_view.set_peer_avatar(p['name'], p['avatar'])
            self.chat_view.set_peer_meta(p['status'] != 'offline', p['hops'], p['link_type'])

    def _send(self, text):
        if self.active_chat == 'Public':
            raw = make_broadcast(identity.SELF_ID, text)
        else:
            raw = make_chat(identity.SELF_ID, self.active_chat, text)
        outgoing.put(json.loads(raw))
        self.chat_view.add_message(self.active_chat, self.my_name, text, mine=True, timestamp=time.time())

    def _send_file(self, filepath):
        if self.active_chat == 'Public':
            self.toasts.show('Pick a contact to send a file.', kind='warn')
            return
        ip = self.mesh.neighbor_ip(self.active_chat) if self.mesh else None
        if not ip:
            self.toasts.show('Files need a direct connection. This peer is only reachable through a relay (multiple hops).', kind='warn')
            return
        name = self.contact_list.display_name(self.active_chat)
        threading.Thread(target=file_transfer.send_file, args=(ip, filepath, name, self.my_name, identity.SELF_ID), daemon=True).start()
        self.chat_view.add_file(self.active_chat, self.my_name, filepath, mine=True, timestamp=time.time())

    def _open_settings(self):
        SettingsView(self, self.my_name, self.my_ip, identity.SELF_ID, on_save_name=self._update_name)

    def _update_name(self, name):
        self.my_name = name
        identity.set_identity(name, identity.get_avatar())
        self.contact_list.update_profile(name, identity.get_avatar())
        settings.save(name=name)

    def _add_peer(self, ip):
        if self.manager:
            self.manager.add_manual_target(ip)
        self.toasts.show(f'Connecting to {ip}…', kind='info', duration=5000)

    def _host_addresses(self):
        # Prefer IPs reported by the mDNS daemon (includes link-local 169.254.x.x).
        mdns_ips = mdns.get_self_ips()
        port = self.manager.listen_port() if self.manager else TCP_PORT
        if mdns_ips:
            addrs = [f'{ip}:{port}' for ip in mdns_ips]
            addrs.append(f'127.0.0.1:{port}')
        elif self.manager:
            addrs = self.manager.host_addresses() or [f'{self.my_ip}:{port}']
        else:
            addrs = [f'{self.my_ip}:{port}']
        return self._prefer_lan_addresses(addrs)

    def _prefer_lan_addresses(self, addrs):
        return sorted(addrs, key=lambda a: (a.startswith('127.'), a))

    def _show_host_info(self):
        addrs = self._host_addresses()
        if mdns.available():
            auto_line = '✓ Auto-discoverable — other Netpigeon users on the same\n  network (or direct cable) will connect automatically.\n'
        else:
            auto_line = '⚠ Auto-discovery unavailable (Node.js not found).\n  Share an address below and ask the other person to click Join.\n'

        lines = '\n'.join(f'  {a}' for a in addrs)
        msg = (f'You are hosting on this device.\n\n'
               f'{auto_line}\n'
               f'Your addresses:\n{lines}\n\n'
               f'Works without internet. Use 127.0.0.1 only for another Netpigeon window on this same computer.')
        self.toasts.show(msg, kind='info', duration=12000)

    def _start_local_router(self):
        self.router_mode = True
        self._update_pill()
        self._refresh_inspector()
        addrs = self._host_addresses()
        lines = '\n'.join(f'  {a}' for a in addrs)
        msg = (f'Local Router is on.\n\n'
               f'Other computers should click Join and enter:\n{lines}\n\n'
               f'This device will relay Netpigeon messages between connected peers. Normal chat mode is still available.')
        self.toasts.show(msg, kind='info', duration=14000)

    def _stop_local_router(self):
        self.router_mode = False
        self._update_pill()
        self._refresh_inspector()
        self.toasts.show('Local Router is off. Normal Host/Join mesh chat is still available.', kind='info', duration=6000)

    def _show_bluetooth_help(self):
        self.toasts.show(hotspot.bluetooth_help(), kind='info', duration=11000)

    def _create_hotspot(self):
        self.toasts.show(hotspot.suggest(), kind='info', duration=11000)

    def _poll_incoming(self):
        try:
            while True:
                self._dispatch(incoming.get_nowait())
        except Exception:
            pass
        finally:
            self.after(100, self._poll_incoming)

    def _dispatch(self, msg):
        kind = msg.get('type')
        if kind in ('peer_join', 'peer_update'):
            self._on_peer(msg, joined=kind == 'peer_join')
        elif kind == 'peer_leave':
            self._on_peer_leave(msg)
        elif kind == 'chat':
            self._on_chat(msg)
        elif kind == 'file_received':
            self._on_file(msg)
        elif kind == 'net_error':
            self._on_net_error(msg)

    def _on_net_error(self, msg):
        port = msg.get('port')
        what = msg.get('what', 'networking')
        self.toasts.show(
            f"Can't start {what} (port {port} is busy). Another copy of Netpigeon is "
            f"probably already running, or a previous one didn't close. Quit it (or any "
            f"app using port {port}) and reopen — messages can't send/receive until then.",
            kind='warn', duration=15000)

    def _on_peer(self, msg, joined):
        cid = msg['self_id']
        status = 'online' if msg.get('hops', 1) <= 1 else 'multihop'
        self.peers[cid] = {'name': msg.get('name', cid[:8]), 'avatar': msg.get('avatar'), 'hops': msg.get('hops', 1), 'status': status, 'link_type': msg.get('link_type', 'lan')}
        self.contact_list.upsert_peer(cid, self.peers[cid]['name'], self.peers[cid]['avatar'], hops=self.peers[cid]['hops'], status=status, link_type=self.peers[cid]['link_type'])
        if joined:
            self.toasts.show(f"{self.peers[cid]['name']} joined the mesh", kind='join')
        if self.active_chat == cid:
            self.chat_view.set_peer_meta(True, self.peers[cid]['hops'], self.peers[cid]['link_type'])
        self.contact_list.set_selected(self.active_chat)
        self._update_pill()
        self._refresh_inspector()

    def _on_peer_leave(self, msg):
        cid = msg['self_id']
        peer = self.peers.pop(cid, None)
        self.contact_list.remove_peer(cid)
        self.contact_list.set_selected(self.active_chat)
        if peer:
            self.toasts.show(f"{peer['name']} left the mesh", kind='leave')
        if self.active_chat == cid:
            self.chat_view.set_peer_meta(False)
        self._update_pill()
        self._refresh_inspector()

    def _ensure_contact(self, chat_id, name):
        if chat_id == 'Public' or chat_id in self.peers:
            return
        self.peers[chat_id] = {'name': name or chat_id[:8], 'avatar': None, 'hops': 1, 'status': 'online', 'link_type': 'lan'}
        self.contact_list.upsert_peer(chat_id, self.peers[chat_id]['name'], None, hops=1, status='online', link_type='lan')

    def _on_chat(self, msg):
        from_id = msg.get('from')
        from_name = msg.get('from_name', '?')
        chat_id = 'Public' if msg.get('to') == 'broadcast' else from_id
        self._ensure_contact(chat_id, from_name)
        text = msg.get('payload', {}).get('text', '')
        self.chat_view.add_message(chat_id, from_name, text, mine=False, timestamp=msg.get('timestamp'), hops=msg.get('hops', 0))
        if chat_id != self.active_chat:
            self.contact_list.mark_unread(chat_id)
            prefix = f'{from_name} (Public)' if chat_id == 'Public' else from_name
            self.toasts.show(f'{prefix}: {text[:40]}', kind='info')

    def _on_file(self, msg):
        from_name = msg.get('from', '?')
        chat_id = msg.get('from_id') or from_name
        self._ensure_contact(chat_id, from_name)
        self.chat_view.add_file(chat_id, from_name, msg.get('path'), msg.get('filename'), msg.get('status', 'ok'), mine=False, timestamp=time.time())
        if chat_id != self.active_chat:
            self.contact_list.mark_unread(chat_id)
        self.toasts.show(f"File from {from_name}: {msg.get('filename')}", kind='file')

    def _peer_list_for_ui(self):
        out = []
        for cid, p in self.peers.items():
            entry = dict(p, self_id=cid)
            if self.mesh:
                info = self.mesh.route_info(cid)
                entry['next_hop'] = info[0] if info else None
            out.append(entry)
        return out

    def _refresh_inspector(self):
        self.network_panel.update(self._peer_list_for_ui(), self.my_name, router_mode=self.router_mode, router_addresses=self._host_addresses() if self.router_mode else None)

    def _update_pill(self):
        neighbors = sum((1 for p in self.peers.values() if p['hops'] <= 1))
        label = 'Local router' if self.router_mode else 'Local network'
        self.pill.update_summary(label, neighbors, len(self.peers), connected=True)

    def run(self):
        self.mainloop()
