# -*- coding: utf-8 -*-
"""Zero-dependency Native Chrome DevTools Protocol (CDP) client using Python stdlib only.

Eliminates Playwright / pip / external Python requirements completely so packaged
BrowserBenchLab.exe works in 1 click on any clean Windows 10/11 PC!
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import socket
import struct
import time
import urllib.request
from urllib.parse import urlsplit


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


_DIRECT_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_get_json(url: str, timeout: float = 3.0):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with _DIRECT_OPENER.open(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def wait_for_cdp(port: int, proc=None, timeout: float = 18.0):
    deadline = time.perf_counter() + timeout
    ver_url = f"http://127.0.0.1:{port}/json/version"
    list_url = f"http://127.0.0.1:{port}/json/list"
    while time.perf_counter() < deadline:
        if proc is not None and proc.poll() is not None:
            raise RuntimeError(f"Browser exited early (code {proc.returncode})")
        try:
            ver = http_get_json(ver_url, timeout=1.5)
            targets = http_get_json(list_url, timeout=1.5)
            if isinstance(ver, dict) and ver.get("webSocketDebuggerUrl"):
                return ver, targets if isinstance(targets, list) else []
        except Exception:
            pass
        time.sleep(0.15)
    raise TimeoutError("Timed out waiting for browser CDP endpoint")


class SimpleCDPClient:
    """Minimal RFC 6455 WebSocket client tailored for local 127.0.0.1 Chrome DevTools Protocol."""

    def __init__(self, ws_url: str, timeout: float = 20.0):
        parts = urlsplit(ws_url)
        host = parts.hostname or "127.0.0.1"
        port = parts.port or 80
        path = parts.path or "/"
        if parts.query:
            path += "?" + parts.query

        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        self._buf = bytearray()
        self._next_id = 1
        self.events = []

        key = base64.b64encode(os.urandom(16)).decode("ascii")
        handshake = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n"
            f"\r\n"
        ).encode("ascii")
        self.sock.sendall(handshake)

        # Read HTTP upgrade response headers
        while b"\r\n\r\n" not in self._buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("CDP WebSocket closed during handshake")
            self._buf.extend(chunk)
        hdr_end = self._buf.index(b"\r\n\r\n")
        header_txt = self._buf[:hdr_end].decode("latin1", errors="replace")
        del self._buf[:hdr_end + 4]
        if " 101 " not in header_txt.splitlines()[0]:
            raise ConnectionError(f"CDP WebSocket upgrade failed: {header_txt.splitlines()[0]}")
        expected = base64.b64encode(
            hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
        ).decode("ascii")
        if expected not in header_txt:
            raise ConnectionError("Invalid Sec-WebSocket-Accept from CDP endpoint")

    def close(self):
        try:
            self._send_frame(0x8, b"")
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass

    def _read_exact(self, n: int) -> bytes:
        while len(self._buf) < n:
            chunk = self.sock.recv(max(4096, n - len(self._buf)))
            if not chunk:
                raise ConnectionError("CDP WebSocket closed")
            self._buf.extend(chunk)
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def _send_frame(self, opcode: int, payload: bytes):
        mask_key = os.urandom(4)
        length = len(payload)
        hdr = bytearray([0x80 | (opcode & 0x0F)])
        if length < 126:
            hdr.append(0x80 | length)
        elif length < 65536:
            hdr.append(0x80 | 126)
            hdr.extend(struct.pack("!H", length))
        else:
            hdr.append(0x80 | 127)
            hdr.extend(struct.pack("!Q", length))
        hdr.extend(mask_key)
        masked = bytes(b ^ mask_key[i & 3] for i, b in enumerate(payload))
        self.sock.sendall(bytes(hdr) + masked)

    def _recv_message(self, timeout: float | None = None) -> dict | None:
        if timeout is not None:
            self.sock.settimeout(max(0.05, timeout))
        fragments = bytearray()
        msg_opcode = None
        while True:
            b1, b2 = self._read_exact(2)
            fin = bool(b1 & 0x80)
            opcode = b1 & 0x0F
            masked = bool(b2 & 0x80)
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._read_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._read_exact(8))[0]
            mask = self._read_exact(4) if masked else None
            data = self._read_exact(length) if length else b""
            if mask:
                data = bytes(b ^ mask[i & 3] for i, b in enumerate(data))

            if opcode == 0x8:  # Close
                raise ConnectionError("CDP WebSocket closed by peer")
            if opcode == 0x9:  # Ping -> Pong
                self._send_frame(0xA, data)
                continue
            if opcode == 0xA:  # Pong
                continue

            if opcode != 0x0:
                msg_opcode = opcode
            fragments.extend(data)
            if fin:
                if msg_opcode == 0x1:
                    return json.loads(fragments.decode("utf-8", errors="replace"))
                return None

    def send(self, method: str, params: dict | None = None, timeout: float = 20.0, session_id: str | None = None) -> dict:
        cid = self._next_id
        self._next_id += 1
        req = {"id": cid, "method": method}
        if params:
            req["params"] = params
        if session_id:
            req["sessionId"] = session_id
        self._send_frame(0x1, json.dumps(req).encode("utf-8"))

        deadline = time.perf_counter() + timeout
        while True:
            rem = deadline - time.perf_counter()
            if rem <= 0:
                raise TimeoutError(f"CDP timeout waiting for {method}")
            msg = self._recv_message(timeout=rem)
            if not isinstance(msg, dict):
                continue
            if msg.get("id") == cid:
                if "error" in msg:
                    raise RuntimeError(f"CDP {method} error: {msg['error']}")
                return msg.get("result") or {}
            if "method" in msg:
                self.events.append(msg)

    def wait_for_event(self, event_name: str, timeout: float = 35.0, session_id: str | None = None, on_event=None):
        """Drain queued and live events until event_name matches (optionally scoped to session_id)."""
        # First check any already-queued events
        remaining = []
        matched = None
        for ev in self.events:
            if on_event:
                on_event(ev)
            if matched is None and ev.get("method") == event_name and (session_id is None or ev.get("sessionId") == session_id):
                matched = ev
            else:
                remaining.append(ev)
        self.events = remaining
        if matched is not None:
            return matched

        deadline = time.perf_counter() + timeout
        while True:
            rem = deadline - time.perf_counter()
            if rem <= 0:
                raise TimeoutError(f"Timed out waiting for CDP event {event_name}")
            try:
                msg = self._recv_message(timeout=min(rem, 1.0))
            except socket.timeout:
                continue
            if not isinstance(msg, dict) or "method" not in msg:
                continue
            if on_event:
                on_event(msg)
            if msg.get("method") == event_name and (session_id is None or msg.get("sessionId") == session_id):
                return msg
