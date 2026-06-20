import customtkinter as ctk
from ui import theme as T
from ui.avatars import avatar_image

class SettingsView(ctk.CTkToplevel):

    def __init__(self, parent, name, my_ip, self_id, on_save_name=None):
        super().__init__(parent)
        self.title('Settings')
        self.geometry('400x470')
        self.resizable(False, False)
        self.configure(fg_color=T.BG_BASE)
        self.grab_set()
        self.on_save_name = on_save_name
        card = T.make_card(self)
        card.pack(fill='both', expand=True, padx=T.SP_4, pady=T.SP_4)
        ctk.CTkLabel(card, text='Settings', font=T.FONT_H1(), text_color=T.TEXT_PRIMARY).pack(pady=(T.SP_4, T.SP_3))
        self.avatar_lbl = ctk.CTkLabel(card, text='', image=avatar_image(name, 72), width=72, height=72)
        self.avatar_lbl.pack(pady=T.SP_2)
        ctk.CTkLabel(card, text='USERNAME', font=T.FONT_MICRO(), text_color=T.TEXT_MUTED, anchor='w').pack(fill='x', padx=T.SP_5)
        self.name_entry = ctk.CTkEntry(card, height=38)
        self.name_entry.insert(0, name)
        self.name_entry.pack(fill='x', padx=T.SP_5, pady=(T.SP_1, T.SP_3))
        self.name_entry.bind('<KeyRelease>', lambda e: self.avatar_lbl.configure(image=avatar_image(self.name_entry.get() or '?', 72)))
        info = ctk.CTkFrame(card, fg_color=T.SURFACE_3, corner_radius=T.RADIUS_MD)
        info.pack(fill='x', padx=T.SP_5, pady=T.SP_2)
        ctk.CTkLabel(info, text=f'My IP:  {my_ip}', font=T.FONT_META(), text_color=T.TEXT_SECONDARY, anchor='w').pack(fill='x', padx=T.SP_3, pady=(T.SP_2, 0))
        ctk.CTkLabel(info, text=f'Node ID:  {self_id[:12]}…', font=T.FONT_META(), text_color=T.TEXT_SECONDARY, anchor='w').pack(fill='x', padx=T.SP_3, pady=(0, T.SP_2))
        T.primary_button(card, 'Save', self._save).pack(pady=T.SP_4)

    def _save(self):
        name = self.name_entry.get().strip()
        if name and self.on_save_name:
            self.on_save_name(name)
        self.destroy()
