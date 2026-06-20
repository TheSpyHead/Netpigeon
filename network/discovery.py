import socket


def _local_ips():
    """Return all non-loopback IPv4 addresses, including link-local 169.254.x.x."""
    ips = set()

    # Primary method: enumerate network interfaces directly.
    try:
        import netifaces  # optional fast path
        for iface in netifaces.interfaces():
            addrs = netifaces.ifaddresses(iface).get(netifaces.AF_INET, [])
            for a in addrs:
                ip = a.get('addr', '')
                if ip and not ip.startswith('127.'):
                    ips.add(ip)
        if ips:
            return ips
    except ImportError:
        pass

    # Fallback: probe UDP-connect trick for common private ranges + link-local.
    for target in ('10.255.255.255', '192.168.255.255', '172.31.255.255',
                   '169.254.255.255'):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect((target, 1))
            ip = s.getsockname()[0]
            if not ip.startswith('127.'):
                ips.add(ip)
        except OSError:
            pass
        finally:
            s.close()

    # Also try hostname resolution.
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith('127.'):
                ips.add(ip)
    except OSError:
        pass

    # Last resort on Windows/macOS: socket.getaddrinfo with '' gives local addrs.
    try:
        for info in socket.getaddrinfo('', None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith('127.') and ip != '0.0.0.0':
                ips.add(ip)
    except OSError:
        pass

    return ips

def _broadcast_addrs():
    addrs = set()
    for ip in _local_ips():
        octets = ip.split('.')
        if ip.startswith('169.254.'):
            addrs.add('169.254.255.255')
        else:
            octets[-1] = '255'
            addrs.add('.'.join(octets))
    addrs.add('255.255.255.255')
    return addrs
