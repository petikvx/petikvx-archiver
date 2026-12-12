HiddenTears-style constants (Program static constructor):
  Key string: HiddenTearsKey123  (17 UTF-8 bytes)
  IV string:  H1ddenT3ars1v!!    (15 UTF-8 bytes)

.NET Aes.Create() requires Key length 16/24/32 and IV length 16.
This build assigns 17-byte Key and 15-byte IV → CryptographicException inside
RealEncryption(); catch {} swallows errors → no .encrypted files on a real host.

If a lab build fixes lengths to AES-128-CBC (truncate key to 16, pad IV with 0x00):
  Effective key (16 B): HiddenTearsKey12
  Effective IV  (16 B): H1ddenT3ars1v!!\x00\x00
See decrypt_laboratory_aes.py for defensive recovery of *hypothetical* .encrypted output.

Scope: only %USERPROFILE%\Desktop\TestFolder — not full-disk ransomware.