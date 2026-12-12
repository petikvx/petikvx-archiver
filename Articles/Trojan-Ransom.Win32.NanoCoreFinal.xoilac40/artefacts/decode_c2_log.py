#!/usr/bin/env python3
"""
Decode SendToC2 payloads (XOR + Base64) from xoilac40.tv_ransome.

Usage:
  python3 decode_c2_log.py --b64 '...'
  python3 decode_c2_log.py --query 'd%3D...'   # URL fragment from proxy logs
  grep KEYLOG c2.log | while read -r line; do ...  # plaintext in local c2.log on victim
"""

from __future__ import annotations

import argparse
import base64
import urllib.parse

XOR_KEY = bytes((i ^ 0xAA) & 0xFF for i in range(32))


def xor_decrypt(data: bytes) -> bytes:
    out = bytearray(len(data))
    for i, b in enumerate(data):
        out[i] = b ^ XOR_KEY[i % len(XOR_KEY)]
    return bytes(out)


def decode_payload(b64_text: str) -> str:
    raw = base64.b64decode(b64_text)
    return xor_decrypt(raw).decode("utf-8", errors="replace")


def main() -> int:
    p = argparse.ArgumentParser(description="Decode C2 /log?d= XOR+Base64 payloads")
    p.add_argument("--b64", help="Base64 blob from query parameter d")
    p.add_argument("--query", help="URL-encoded d= value or full query string")
    args = p.parse_args()
    if not args.b64 and not args.query:
        p.print_help()
        return 2
    b64 = args.b64
    if args.query:
        q = args.query
        if "d=" in q:
            q = urllib.parse.parse_qs(urllib.parse.urlparse("http://x/?" + q.lstrip("?")).query).get(
                "d", [q]
            )[0]
        else:
            q = urllib.parse.unquote(q)
        b64 = q
    print(decode_payload(b64))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())