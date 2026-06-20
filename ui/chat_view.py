import os
import sys
import subprocess
import customtkinter as ctk
from PIL import Image
from ui import theme as T
from ui.components import MessageBubble, EmptyState
from ui.avatars import avatar_image
IMAGE_EXTS = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp'}
EMOJI_CHOICES = (
    '😀', '😂', '😊', '😍', '😎', '😭', '😅', '🥳',
    '👍', '🙏', '👏', '💪', '🔥', '✨', '💯', '❤️',
    '👀', '🤝', '🤔', '🙌', '🎉', '✅', '🚀', '💬',
)

def open_path(path):
    if not path or not os.path.exists(path):
        return
    try:
        if sys.platform == 'darwin':
            subprocess.run(['open', path])
        elif os.name == 'nt':
            os.startfile(path)
        else:
            subprocess.run(['xdg-open', path])
    except OSError:
        pass

class ChatView(ctk.CTkFrame):

    def __init__(self, parent, on_send, on_file):
        super().__init__(parent, fg_color=T.SURFACE_1)
        self.on_send = on_send
        self.on_file = on_file
        self.active = 'Public'
        self.logs = {'Public': []}
        self._img_refs = []
        self._emoji_picker = None
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        header = ctk.CTkFrame(self, fg_color=T.SURFACE_2, corner_radius=0, height=64)
        header.grid(row=0, column=0, sticky='ew')
        header.grid_propagate(False)
        header.grid_columnconfigure(1, weight=1)
        self.header_avatar = ctk.CTkLabel(header, text='#', font=T.font(20), text_color=T.ACCENT, width=40)
        self.header_avatar.grid(row=0, column=0, rowspan=2, padx=(T.SP_4, T.SP_3), pady=T.SP_2)
        self.title_label = ctk.CTkLabel(header, text='Public', font=T.FONT_H2(), text_color=T.TEXT_PRIMARY, anchor='w')
        self.title_label.grid(row=0, column=1, sticky='sw', pady=(T.SP_2, 0))
        self.subtitle_label = ctk.CTkLabel(header, text='Everyone on the mesh', font=T.FONT_META(), text_color=T.TEXT_MUTED, anchor='w')
        self.subtitle_label.grid(row=1, column=1, sticky='nw', pady=(0, T.SP_2))
        self.chat_area = ctk.CTkScrollableFrame(self, fg_color='transparent')
        self.chat_area.grid(row=1, column=0, sticky='nsew', padx=T.SP_3, pady=T.SP_2)
        self.chat_area.grid_columnconfigure(0, weight=1)
        self._build_composer()
        self._refresh()

    def _build_composer(self):
        wrap = ctk.CTkFrame(self, fg_color='transparent')
        wrap.grid(row=2, column=0, sticky='ew', padx=T.SP_3, pady=T.SP_3)
        wrap.grid_columnconfigure(0, weight=1)
        bar = ctk.CTkFrame(wrap, fg_color=T.SURFACE_2, corner_radius=T.RADIUS_LG)
        bar.grid(row=0, column=0, sticky='ew')
        bar.grid_columnconfigure(2, weight=1)
        T.icon_button(bar, '＋', self._pick_file).grid(row=0, column=0, padx=(T.SP_2, 0), pady=T.SP_2)
        self.emoji_btn = T.icon_button(bar, '☺', self._toggle_emoji_picker)
        self.emoji_btn.grid(row=0, column=1, padx=(T.SP_1, 0), pady=T.SP_2)
        self.entry = ctk.CTkEntry(bar, height=40, fg_color='transparent', border_width=0)
        self.entry.grid(row=0, column=2, sticky='ew', padx=T.SP_2)
        self.entry.bind('<Return>', lambda e: self._send())
        ctk.CTkButton(bar, text='➤', width=40, height=40, font=T.font(16), corner_radius=T.RADIUS_PILL, command=self._send).grid(row=0, column=3, padx=(0, T.SP_2), pady=T.SP_2)

    def set_active(self, chat_id, title, is_public=False):
        self.active = chat_id
        self.logs.setdefault(chat_id, [])
        self.title_label.configure(text=title)
        if is_public:
            self.header_avatar.configure(text='#', image=None, font=T.font(20))
            self.subtitle_label.configure(text='Everyone on the mesh')
        else:
            self.header_avatar.configure(text='', image=None)
        self.entry.delete(0, 'end')
        self._close_emoji_picker()
        self._refresh()
        self.after(50, self.entry.focus_set)

    def set_peer_meta(self, online=True, hops=1, link_type='lan'):
        link = 'Bluetooth' if link_type == 'ble' else 'LAN'
        if not online:
            self.subtitle_label.configure(text='offline')
        elif hops and hops > 1:
            self.subtitle_label.configure(text=f'online · via {hops} hops · {link}')
        else:
            self.subtitle_label.configure(text=f'online · neighbor · {link}')

    def set_peer_avatar(self, name, avatar):
        if self.active == 'Public':
            return
        if isinstance(avatar, str) and avatar and (len(avatar) <= 2) and (not avatar.isalnum()):
            self.header_avatar.configure(text=avatar, image=None, font=T.font(22))
        else:
            self.header_avatar.configure(text='', image=avatar_image(name, 40))

    def add_message(self, chat_id, sender, text, mine=False, timestamp=None, hops=0):
        self._append(chat_id, {'kind': 'text', 'sender': sender, 'text': text, 'mine': mine, 'timestamp': timestamp, 'hops': hops})

    def add_file(self, chat_id, sender, path, filename=None, status='ok', mine=False, timestamp=None):
        self._append(chat_id, {'kind': 'file', 'sender': sender, 'path': path, 'filename': filename or (os.path.basename(path) if path else 'file'), 'status': status, 'mine': mine, 'timestamp': timestamp, 'hops': 0})

    def _append(self, chat_id, entry):
        self.logs.setdefault(chat_id, []).append(entry)
        if chat_id == self.active:
            self._refresh()

    def _refresh(self):
        for w in self.chat_area.winfo_children():
            w.destroy()
        self._img_refs.clear()
        entries = self.logs.get(self.active, [])
        if not entries:
            EmptyState(self.chat_area, glyph='💬', title='No messages yet', subtitle='Say hi — messages relay across the mesh.').grid(pady=T.SP_6)
            return
        prev_sender = None
        prev_mine = None
        for entry in entries:
            show_sender = not (entry['sender'] == prev_sender and entry['mine'] == prev_mine)
            MessageBubble(self.chat_area, entry['sender'], mine=entry['mine'], text=entry.get('text') if entry['kind'] == 'text' else None, file_path=entry.get('path') if entry['kind'] == 'file' else None, filename=entry.get('filename') if entry['kind'] == 'file' else None, status=entry.get('status', 'ok'), timestamp=entry.get('timestamp'), hops=entry.get('hops', 0), show_sender=show_sender, on_open=open_path, image_loader=self._load_thumb).grid(sticky='ew', pady=0)
            prev_sender, prev_mine = (entry['sender'], entry['mine'])
        self.after(50, lambda: self.chat_area._parent_canvas.yview_moveto(1.0))

    def _load_thumb(self, path, max_w=280, max_h=280):
        try:
            im = Image.open(path)
            w, h = im.size
            scale = min(max_w / w, max_h / h, 1.0)
            size = (max(1, int(w * scale)), max(1, int(h * scale)))
            cimg = ctk.CTkImage(light_image=im, dark_image=im, size=size)
            self._img_refs.append(cimg)
            return cimg
        except Exception:
            return None

    def _send(self):
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, 'end')
        self._close_emoji_picker()
        self.on_send(text)

    def _pick_file(self):
        from tkinter import filedialog
        path = filedialog.askopenfilename()
        if path:
            self.on_file(path)

    def _toggle_emoji_picker(self):
        if self._emoji_picker and self._emoji_picker.winfo_exists():
            self._close_emoji_picker()
            return
        picker = ctk.CTkToplevel(self)
        picker.overrideredirect(True)
        picker.attributes('-topmost', True)
        picker.configure(fg_color=T.SURFACE_FLOAT)
        picker.bind('<Escape>', lambda e: self._close_emoji_picker())
        self._emoji_picker = picker

        panel = ctk.CTkFrame(picker, fg_color=T.SURFACE_FLOAT, corner_radius=T.RADIUS_LG, border_width=1, border_color=T.BORDER_SUBTLE)
        panel.pack(padx=1, pady=1)
        for idx, emoji in enumerate(EMOJI_CHOICES):
            btn = ctk.CTkButton(panel, text=emoji, width=34, height=32, font=T.font(18), fg_color='transparent', hover_color=T.SURFACE_3, corner_radius=T.RADIUS_SM, command=lambda e=emoji: self._insert_emoji(e))
            btn.grid(row=idx // 8, column=idx % 8, padx=2, pady=2)

        self.update_idletasks()
        x = self.emoji_btn.winfo_rootx()
        y = self.emoji_btn.winfo_rooty() - picker.winfo_reqheight() - T.SP_2
        picker.geometry(f'+{x}+{max(0, y)}')
        picker.focus()

    def _insert_emoji(self, emoji):
        try:
            index = self.entry.index('insert')
        except Exception:
            index = 'end'
        self.entry.insert(index, emoji)
        self.entry.focus_set()

    def _close_emoji_picker(self):
        if self._emoji_picker and self._emoji_picker.winfo_exists():
            self._emoji_picker.destroy()
        self._emoji_picker = None
