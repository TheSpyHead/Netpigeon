from tkinter import filedialog

def pick_file():
    path = filedialog.askopenfilename(title='Select a file to send', filetypes=[('All files', '*.*')])
    return path if path else None

def pick_save_location(filename):
    path = filedialog.asksaveasfilename(initialfile=filename, title='Save received file', filetypes=[('All files', '*.*')])
    return path if path else None
