import customtkinter as ctk
from ui import theme as T
_ACCENT = {'info': T.ACCENT, 'join': T.SUCCESS, 'leave': T.TEXT_MUTED, 'file': T.BLUETOOTH, 'warn': T.WARN}

class ToastManager:

    def __init__(self, root):
        self.root = root
        self._active = []

    def show(self, text, kind='info', duration=3500):
        toast = ctk.CTkFrame(self.root, fg_color=T.SURFACE_FLOAT, corner_radius=T.RADIUS_LG, border_width=0)
        toast.grid_columnconfigure(1, weight=1)
        bar = ctk.CTkFrame(toast, width=4, fg_color=_ACCENT.get(kind, T.ACCENT), corner_radius=T.RADIUS_PILL)
        bar.grid(row=0, column=0, sticky='ns', padx=(T.SP_2, 0), pady=T.SP_2)
        ctk.CTkLabel(toast, text=text, font=T.FONT_META(), text_color=T.TEXT_PRIMARY, wraplength=260, justify='left').grid(row=0, column=1, sticky='ew', padx=T.SP_3, pady=T.SP_3)
        ctk.CTkButton(toast, text='x', width=26, height=26, font=T.font(12, 'bold'), fg_color='transparent', hover_color=T.SURFACE_3, text_color=T.TEXT_SECONDARY, corner_radius=T.RADIUS_PILL, command=lambda: self._dismiss(toast)).grid(row=0, column=2, sticky='ne', padx=(0, T.SP_2), pady=T.SP_2)
        self._active.append(toast)
        self._reflow()
        self.root.after(duration, lambda: self._dismiss(toast))

    def _dismiss(self, toast):
        if toast in self._active:
            self._active.remove(toast)
            toast.destroy()
            self._reflow()

    def _reflow(self):
        y = -16
        for toast in reversed(self._active):
            toast.update_idletasks()
            toast.place(relx=1.0, rely=1.0, x=-16, y=y, anchor='se')
            y -= toast.winfo_reqheight() + 8
