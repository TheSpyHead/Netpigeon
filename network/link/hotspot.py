import sys

def suggest():
    if sys.platform == 'darwin':
        return ("No router needed — make a Wi-Fi everyone shares:\n"
                "1. Turn on a phone's Personal Hotspot (works on battery, no internet needed).\n"
                "2. Join that Wi-Fi on every Mac.\n"
                "3. One person taps Host and shares the address; others tap Join.\n"
                "(macOS can't create a Wi-Fi network from an app.)")
    if sys.platform.startswith('win'):
        return ("No router needed — make a Wi-Fi everyone shares:\n"
                "1. Settings > Network & Internet > Mobile hotspot > turn On (Wi-Fi).\n"
                "   Or use a phone's Personal Hotspot.\n"
                "2. Join that Wi-Fi on every PC.\n"
                "3. One person clicks Host and shares the address; others click Join.")
    return ("No router needed: have every device join one shared Wi-Fi hotspot "
            "(e.g. a phone's), then one person Hosts and the rest Join by address.")

def bluetooth_help():
    if sys.platform.startswith('win'):
        return ('Windows Bluetooth link:\n1. Pair both PCs in Settings > Bluetooth.\n'
                '2. Control Panel > Devices and Printers > right-click the paired PC > '
                'Connect using > Access point.\n3. A Bluetooth PAN adapter gets an IP — read it '
                'with ipconfig, then use Host/Join by that address.')
    if sys.platform == 'darwin':
        return ('macOS removed Bluetooth networking (PAN) in 2021, so Mac-to-Mac Bluetooth data '
                "isn't possible. Instead: have everyone join one phone's hotspot (no internet "
                'needed), then use Host/Join by address.')
    return ('Bluetooth PAN works on Windows. On this OS, use a shared Wi-Fi hotspot, then '
            'Host/Join by address.')
