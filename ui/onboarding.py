import customtkinter as ctk
from ui import theme as T
from ui.avatars import avatar_image

class Onboarding(ctk.CTkToplevel):

    def __init__(self, parent, on_done):
        super().__init__(parent)
        self.title('Welcome to Netpigeon')
        self.geometry('420x440')
        self.resizable(False, False)
        self.configure(fg_color=T.BG_BASE)
        self.grab_set()
        self.on_done = on_done
        self.protocol('WM_DELETE_WINDOW', self._finish)
        card = T.make_card(self)
        card.pack(fill='both', expand=True, padx=T.SP_4, pady=T.SP_4)
        ctk.CTkLabel(card, text='🕊', font=T.font(48)).pack(pady=(T.SP_5, 0))
        ctk.CTkLabel(card, text='Welcome to Netpigeon', font=T.FONT_H1(), text_color=T.TEXT_PRIMARY).pack(pady=(T.SP_2, 0))
        ctk.CTkLabel(card, text='Chat with people nearby — no internet, no router needed.', font=T.FONT_META(), text_color=T.TEXT_MUTED, wraplength=320).pack(pady=(T.SP_1, T.SP_3))
        self.avatar_lbl = ctk.CTkLabel(card, text='', image=avatar_image('You', 72), width=72, height=72)
        self.avatar_lbl.pack(pady=T.SP_2)
        ctk.CTkLabel(card, text='YOUR NAME', font=T.FONT_MICRO(), text_color=T.TEXT_MUTED, anchor='w').pack(fill='x', padx=T.SP_5)
        self.name_entry = ctk.CTkEntry(card, height=40, placeholder_text='e.g. Maria')
        self.name_entry.pack(fill='x', padx=T.SP_5, pady=(T.SP_1, T.SP_4))
        self.name_entry.bind('<KeyRelease>', lambda e: self.avatar_lbl.configure(image=avatar_image(self.name_entry.get() or 'You', 72)))
        self.name_entry.bind('<Return>', lambda e: self._finish())
        T.primary_button(card, 'Start chatting', self._finish).pack(pady=T.SP_2)

    def _finish(self):
        name = self.name_entry.get().strip() or 'You'
        self.grab_release()
        self.destroy()
        self.on_done(name)
