import math
import tkinter as tk
from ui import theme as T

class TopologyCanvas(tk.Canvas):

    def __init__(self, parent, on_select=None, height=240):
        super().__init__(parent, height=height, highlightthickness=0, bg=T.SURFACE_2)
        self._on_select = on_select
        self._hit = {}
        self.bind('<Button-1>', self._click)
        self.bind('<Configure>', lambda e: self._redraw())
        self._peers = []
        self._my_name = 'You'
        self._router_mode = False

    def render(self, peers, my_name='You', router_mode=False):
        self._peers = peers or []
        self._my_name = my_name
        self._router_mode = router_mode
        self._redraw()

    def _node(self, x, y, label, color, chat_id=None, r=18):
        oid = self.create_oval(x - r, y - r, x + r, y + r, fill=color, outline=T.BG_BASE, width=2)
        tid = self.create_text(x, y, text=label[:2].upper(), fill='#FFFFFF', font=('', 10, 'bold'))
        if chat_id:
            self._hit[oid] = chat_id
            self._hit[tid] = chat_id
        self.create_text(x, y + r + 10, text=label[:10], fill=T.TEXT_SECONDARY, font=('', 9))

    def _redraw(self):
        self.delete('all')
        self._hit.clear()
        w = self.winfo_width() or 280
        h = self.winfo_height() or 240
        cx, cy = (w / 2, h / 2)
        inner_r = min(w, h) * 0.28
        outer_r = min(w, h) * 0.44
        neighbors = [p for p in self._peers if p.get('hops', 9) <= 1]
        far = [p for p in self._peers if p.get('hops', 9) > 1]
        pos = {}
        for i, p in enumerate(neighbors):
            a = 2 * math.pi * i / max(1, len(neighbors)) - math.pi / 2
            pos[p['self_id']] = (cx + inner_r * math.cos(a), cy + inner_r * math.sin(a))
        for i, p in enumerate(far):
            a = 2 * math.pi * i / max(1, len(far)) - math.pi / 2 + 0.3
            pos[p['self_id']] = (cx + outer_r * math.cos(a), cy + outer_r * math.sin(a))
        for p in neighbors:
            x, y = pos[p['self_id']]
            self.create_line(cx, cy, x, y, fill=T.BORDER_SUBTLE, width=2)
        for p in far:
            x, y = pos[p['self_id']]
            via = p.get('next_hop')
            ax, ay = pos.get(via, (cx, cy))
            self.create_line(ax, ay, x, y, fill=T.BORDER_SUBTLE, width=1, dash=(3, 3))
        for p in self._peers:
            x, y = pos[p['self_id']]
            online = p.get('status', 'online') != 'offline'
            color = T.BLUETOOTH if p.get('link_type') == 'ble' else T.ACCENT
            if not online:
                color = T.TEXT_MUTED
            self._node(x, y, p.get('name', '?'), color, chat_id=p['self_id'])
        center_label = 'Router' if self._router_mode else self._my_name
        center_color = T.WARN if self._router_mode else T.SUCCESS
        self._node(cx, cy, center_label, center_color, chat_id=None, r=22 if self._router_mode else 20)

    def _click(self, event):
        item = self.find_closest(event.x, event.y)
        if item and item[0] in self._hit and self._on_select:
            self._on_select(self._hit[item[0]])
