#!/usr/bin/env python3
"""
Decrypt files produced by xoilac40.tv_ransome (NanoCoreFinal.RealEncryption).

Algorithm: AES-128-CBC, PKCS7 padding (.NET Aes.Create() defaults).
Key/IV: hardcoded HiddenTears-style strings from the sample static constructor.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Sample static ctor uses UTF-8 strings of invalid lengths (17-byte key, 15-byte IV).
# .NET Aes.Create() rejects them — RealEncryption() always fails in try/catch (see note below).
# These are the effective material if you truncate/pad like typical HiddenTears lab fixes:
_MALWARE_KEY_STR = "HiddenTearsKey123"
_MALWARE_IV_STR = "H1ddenT3ars1v!!"
AES_KEY = _MALWARE_KEY_STR.encode("utf-8")[:16]  # "HiddenTearsKey12"
AES_IV = _MALWARE_IV_STR.encode("utf-8").ljust(16, b"\x00")
ENCRYPTED_SUFFIX = ".encrypted"


def decrypt_ciphertext(ciphertext: bytes) -> bytes:
    try:
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        from cryptography.hazmat.primitives import padding
    except ImportError as exc:
        raise SystemExit(
            "Install dependency: pip install cryptography\n"
            f"({exc})"
        ) from exc

    if len(AES_KEY) not in (16, 24, 32):
        raise ValueError("unexpected key length")
    if len(AES_IV) != 16:
        raise ValueError("IV must be 16 bytes")

    cipher = Cipher(algorithms.AES(AES_KEY), modes.CBC(AES_IV))
    decryptor = cipher.decryptor()
    padded = decryptor.update(ciphertext) + decryptor.finalize()

    unpadder = padding.PKCS7(128).unpadder()
    return unpadder.update(padded) + unpadder.finalize()


def decrypt_file(encrypted_path: Path, output_path: Path | None, inplace: bool) -> None:
    if not encrypted_path.is_file():
        raise FileNotFoundError(encrypted_path)

    plaintext = decrypt_ciphertext(encrypted_path.read_bytes())

    if inplace:
        if encrypted_path.name.endswith(ENCRYPTED_SUFFIX):
            target = encrypted_path.with_name(encrypted_path.name[: -len(ENCRYPTED_SUFFIX)])
        else:
            target = encrypted_path.with_suffix(".decrypted")
        target.write_bytes(plaintext)
        encrypted_path.unlink(missing_ok=True)
        print(f"Restored: {target}")
        return

    if output_path is None:
        if encrypted_path.name.endswith(ENCRYPTED_SUFFIX):
            output_path = encrypted_path.with_name(encrypted_path.name[: -len(ENCRYPTED_SUFFIX)])
        else:
            output_path = encrypted_path.with_name(encrypted_path.name + ".decrypted")

    output_path.write_bytes(plaintext)
    print(f"Wrote: {output_path}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Decrypt .encrypted files from xoilac40.tv_ransome sample."
    )
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        help="File(s) ending in .encrypted",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output file (only valid for a single input file)",
    )
    parser.add_argument(
        "--inplace",
        action="store_true",
        help="Write plaintext beside .encrypted and remove .encrypted file",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Round-trip encrypt/decrypt in memory (no malware execution)",
    )
    args = parser.parse_args()

    if args.self_test:
        sample = b"The quick brown fox jumps over the lazy dog.\n" * 3
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        from cryptography.hazmat.primitives import padding

        padder = padding.PKCS7(128).padder()
        padded = padder.update(sample) + padder.finalize()
        cipher = Cipher(algorithms.AES(AES_KEY), modes.CBC(AES_IV))
        encryptor = cipher.encryptor()
        blob = encryptor.update(padded) + encryptor.finalize()
        recovered = decrypt_ciphertext(blob)
        if recovered != sample:
            print("SELF-TEST FAILED", file=sys.stderr)
            return 1
        print("SELF-TEST OK")
        return 0

    if not args.paths:
        parser.print_help()
        print("\nProvide at least one .encrypted file, or use --self-test.", file=sys.stderr)
        return 2

    if args.output is not None and len(args.paths) != 1:
        print("--output requires exactly one input file", file=sys.stderr)
        return 2

    for path in args.paths:
        try:
            decrypt_file(path, args.output, args.inplace)
        except Exception as e:
            print(f"Error ({path}): {e}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())