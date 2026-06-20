#!/usr/bin/env node
/**
 * Netpigeon LAN discovery daemon — Node.js, no npm dependencies.
 *
 * Works without internet or a router:
 *   - Sends / receives UDP multicast on 239.255.43.21:50010
 *   - Multicast is link-local, so it works over direct cable (169.254.x.x),
 *     ad-hoc Wi-Fi, shared hotspot, or any LAN — no DHCP / internet needed.
 *
 * Prints JSON lines to stdout; reads "stop\n" from stdin to exit.
 * JSON line types:
 *   {"type":"self","ips":["192.168.x.x","169.254.x.x"],"port":50001}
 *   {"type":"peer","id":"...","name":"...","ip":"...","port":50001}
 *   {"type":"hosting","name":"..."}
 */

'use strict';
const dgram  = require('dgram');
const os     = require('os');
const rl     = require('readline');

// ── CLI args ────────────────────────────────────────────────────────────────
const args = process.argv.slice(2);
const get  = (flag, def) => {
  const i = args.indexOf(flag);
  return (i >= 0 && args[i + 1]) ? args[i + 1] : def;
};
const SELF_ID   = get('--id',   'unknown');
const SELF_NAME = get('--name', 'Netpigeon');
const TCP_PORT  = parseInt(get('--port', '50001'), 10);

// ── Constants ────────────────────────────────────────────────────────────────
const MCAST_ADDR = '239.255.43.21';  // private multicast, unique to Netpigeon
const MCAST_PORT = 50010;
const BEACON_MS  = 3000;

// ── Helpers ──────────────────────────────────────────────────────────────────
function emit(obj) {
  process.stdout.write(JSON.stringify(obj) + '\n');
}

function localIPv4() {
  const result = [];
  const ifaces = os.networkInterfaces();
  for (const [, addrs] of Object.entries(ifaces)) {
    for (const a of addrs) {
      if (a.family === 'IPv4' && !a.internal) {
        result.push(a.address);
      }
    }
  }
  return result;
}

// ── Socket setup ─────────────────────────────────────────────────────────────
const sock = dgram.createSocket({ type: 'udp4', reuseAddr: true });

sock.on('error', err => {
  process.stderr.write('discovery socket error: ' + err.message + '\n');
});

sock.on('message', (msg, rinfo) => {
  let beacon;
  try { beacon = JSON.parse(msg.toString()); } catch { return; }
  if (!beacon || beacon.id === SELF_ID) return;  // ignore own packets
  const { id, name, port } = beacon;
  if (!id || !name || !port) return;
  emit({ type: 'peer', id, name, ip: rinfo.address, port });
});

sock.bind(MCAST_PORT, () => {
  // Join multicast on every available interface so we catch link-local too.
  const ifaces = os.networkInterfaces();
  let joined = false;
  for (const [, addrs] of Object.entries(ifaces)) {
    for (const a of addrs) {
      if (a.family === 'IPv4' && !a.internal) {
        try {
          sock.addMembership(MCAST_ADDR, a.address);
          joined = true;
        } catch {
          // some interfaces may reject multicast — that's OK
        }
      }
    }
  }
  if (!joined) {
    // last-resort: try without specifying interface
    try { sock.addMembership(MCAST_ADDR); } catch { /* ignore */ }
  }
  sock.setMulticastTTL(4);  // stay local (4 hops max)
  sock.setMulticastLoopback(false);

  // Announce own IPs right away
  const ips = localIPv4();
  emit({ type: 'self', ips, port: TCP_PORT });
  emit({ type: 'hosting', name: SELF_NAME });

  // Periodic beacon
  function sendBeacon() {
    const payload = Buffer.from(JSON.stringify({
      id:   SELF_ID,
      name: SELF_NAME,
      port: TCP_PORT,
    }));
    sock.send(payload, 0, payload.length, MCAST_PORT, MCAST_ADDR);
  }

  sendBeacon();
  setInterval(sendBeacon, BEACON_MS);
});

// ── Stdin: accept "stop" to exit cleanly ────────────────────────────────────
if (process.stdin.isTTY === false || true) {
  const reader = rl.createInterface({ input: process.stdin });
  reader.on('line', line => {
    if (line.trim() === 'stop') process.exit(0);
  });
  reader.on('close', () => process.exit(0));
}

process.on('SIGTERM', () => process.exit(0));
process.on('SIGINT',  () => process.exit(0));
