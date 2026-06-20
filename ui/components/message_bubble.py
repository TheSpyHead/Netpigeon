import os
import time
import customtkinter as ctk
from ui import theme as T
IMAGE_EXTS = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp'}

def _fmt_time(ts):
    if not ts:
        return ''
    try:
        return time.strftime('%H:%M', time.localtime(ts))
    except (ValueError, OSError):
        return ''

class MessageBubble(ctk.CTkFrame):

    def __init__(self, parent, sender_name, mine=False, text=None, file_path=None, filename=None, status='ok', timestamp=None, hops=0, show_sender=True, on_open=None, image_loader=None, **kw):
        kw.setdefault('fg_color', 'transparent')
        super().__init__(parent, **kw)
        self.grid_columnconfigure(0, weight=1)
        bubble_color = T.ACCENT if mine else T.SURFACE_3
        text_color = '#FFFFFF' if mine else T.TEXT_PRIMARY
        col = 0
        anchor = 'e' if mine else 'w'
        bubble = ctk.CTkFrame(self, fg_color=bubble_color, corner_radius=T.RADIUS_BUBBLE)
        bubble.grid(row=0, column=col, sticky=anchor, padx=T.SP_2, pady=T.SP_1)
        if show_sender and (not mine):
            ctk.CTkLabel(bubble, text=sender_name, font=T.FONT_MICRO(), text_color=T.ACCENT_HOVER, anchor='w').pack(fill='x', padx=T.SP_3, pady=(T.SP_2, 0))
        if text is not None:
            ctk.CTkLabel(bubble, text=text, font=T.FONT_BODY(), text_color=text_color, wraplength=460, justify='left', anchor='w').pack(fill='x', padx=T.SP_3, pady=(T.SP_2, T.SP_1))
        elif file_path is not None or filename is not None:
            self._render_file(bubble, file_path, filename, status, text_color, on_open, image_loader)
        meta = _fmt_time(timestamp)
        if hops and hops > 1:
            meta = (meta + '  ·  ' if meta else '') + f'via {hops} hops'
        if meta:
            ctk.CTkLabel(bubble, text=meta, font=T.font(10), text_color='#DCE4FF' if mine else T.TEXT_MUTED, anchor='e').pack(fill='x', padx=T.SP_3, pady=(0, T.SP_2))

    def _render_file(self, bubble, path, filename, status, text_color, on_open, image_loader):
        filename = filename or (os.path.basename(path) if path else 'file')
        ext = os.path.splitext(filename)[1].lower()
        if status == 'corrupted':
            ctk.CTkLabel(bubble, text=f'⚠ {filename} (transfer corrupted)', font=T.FONT_BODY(), text_color=T.DANGER, anchor='w').pack(fill='x', padx=T.SP_3, pady=T.SP_2)
            return
        if ext in IMAGE_EXTS and path and os.path.exists(path) and image_loader:
            img = image_loader(path)
            if img is not None:
                lbl = ctk.CTkLabel(bubble, image=img, text='')
                lbl.pack(padx=T.SP_2, pady=T.SP_2)
                if on_open:
                    lbl.bind('<Button-1>', lambda e, p=path: on_open(p))
                return
        chip = ctk.CTkButton(bubble, text=f'📄  {filename}', anchor='w', fg_color=T.SURFACE_2, hover_color=T.SURFACE_FLOAT, text_color=text_color, corner_radius=T.RADIUS_SM, command=(lambda: on_open(path)) if on_open else None)
        chip.pack(fill='x', padx=T.SP_2, pady=T.SP_2)
