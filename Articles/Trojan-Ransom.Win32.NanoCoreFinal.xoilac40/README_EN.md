# xoilac40.tv (NanoCoreFinal): multi-feature .NET RAT, faux HiddenTears ransom, and C2 at `xoilac40.tv`

Language: English | French version: [README.md](README.md)

**Sample:** `xoilac40.tv_ransome.exe`  
**Family / style:** **NanoCore**-like client (`NanoCoreFinal` namespace, User-Agent `NanoCore/1.2`) — stealer / RAT plus **cosmetic** ransomware behaviour  
**Folder:** `Trojan-Ransom.Win32.NanoCoreFinal.xoilac40` — from archive `261212-v8hdrsde35_pw_infected` (password / infected set)  
**Visible markers:** `RANSOM_NOTE.txt`, wallpaper `wall.bmp`, target extension `.encrypted` (**TestFolder** scope only)  
**Sources:** CLR PE + ILSpy decompile (`xoilac40.tv_ransome-src/`) — **not executed** on the analysis host

Despite the filename, the code is a **.NET WinForms** client that chains aggressive persistence, data theft, HTTP/TCP C2, USB spreading, and **locker-style nuisance** (hosts, VSS, IFEO). The “encryption” block reuses **HiddenTears** constants but, in **this** build, it likely **cannot** encrypt because AES key/IV lengths are invalid — while still dropping notes, wallpaper, and decoy mutexes to skew automated verdicts.

> **Defensive / IR** analysis. Sample **not run** locally. **No operator private key**; embedded AES strings are lab material, not production ransomware.

---

## TL;DR

- **PE32 .NET 4.0 GUI**, 40,448 bytes, assembly `xoilac40.tv_ransome`, 3 CLR sections. Hashes: see §10.
- **Entry gate:** no password — immediate exit on **debugger**, **VM** (VMware/VBox), or failed **timing check** (`IsDebuggerPresent`, `DetectVM`, `TimingCheck`).
- **Embedded C2:** domain **`xoilac40.tv`**, HTTP **22401** (`/log`, `/cmd`), reverse shell TCP **5555**. Config bug: `C2_DOMAIN = "http://xoilac40.tv"` while code adds another `http://` → **malformed** URLs and invalid TCP hostname **as decompiled**.
- **Exfil:** deterministic XOR `(i ^ 0xAA)` + Base64 in GET; **plaintext** copy in `C:\ProgramData\WindowsUpdate\c2.log`. User-Agent **`NanoCore/1.2`**.
- **Real impact:** keylog, 15 s screenshots, clipboard, webcam/mic, Wi-Fi (`netsh`), Desktop/Documents/Downloads files (&lt; 5 MB), Chrome/Edge, Credential Manager → `Stolen\` + C2.
- **“Ransom”:** AES on `%USERPROFILE%\Desktop\TestFolder` only; **17 / 15 byte** keys → .NET `Aes.Create()` fails (empty catch) — **encryption likely dead**. Fake BTC note (genesis address).
- **Persistence / spread:** Run `WindowsUpdateService`, `tcpmon.exe`, schtasks `MicrosoftWindowsUpdate`, BootExecute, IFEO on `taskmgr`/`regedit`/`msconfig`, USB `SystemHelper.exe` + `autorun.inf`, account **`WindowsUpdater` / `P@ssw0rd123`**.
- **Anti-recovery / annoyance:** `vssadmin` / `wmic shadowcopy`, Safe Mode, Regedit/TaskMgr, firewall off, Defender `Set-MpPreference`, mutex **`Global\{A1B2C3D4-…}`** plus WannaCry/LockBit/Ryuk/REvil decoys.

---

## 0. Code ↔ SOC synthesis

- **.NET / WinForms runtime**
  → PE32 GUI, Mono/.Net assembly; `mscoree`; `net40` + `UseWindowsForms`

- **Single-instance mutex** `Global\{A1B2C3D4-E5F6-4789-AB0C-1D2E3F4A5B6C}`
  → [mutexes.txt](artefacts/mutexes.txt); second instance exits after `Main` phase 13

- **Working directory** `C:\ProgramData\WindowsUpdate` + `Stolen\`
  → `install.log`, `c2.log`, `keylog.txt`, `wall.bmp`

- **C2 / network**
  → [c2_protocol_README.txt](artefacts/c2_protocol_README.txt); decoder [decode_c2_log.py](artefacts/decode_c2_log.py)

- **Note** `RANSOM_NOTE.txt` (three locations)
  → [ransom_note.txt](artefacts/ransom_note.txt)

- **Wallpaper** “YOUR FILES ARE ENCRYPTED!”
  → built at runtime; reconstruction [wallpaper_reconstructed.bmp](artefacts/wallpaper_reconstructed.bmp)

- **Extension** `.encrypted` (HiddenTears)
  → [aes_hidden_tears_README.txt](artefacts/aes_hidden_tears_README.txt) — **likely broken crypto** on this build

- **Decompiled sources**
  → [Program.cs](xoilac40.tv_ransome-src/NanoCoreFinal/Program.cs), [Config.cs](xoilac40.tv_ransome-src/NanoCoreFinal/Config.cs)

---

## 0bis. Attack chain and diagrams

All steps below are **from decompiled code** — **not observed live** (sample not executed).

1. **Entry `Main` [STAThread].** Create `WORK_DIR` / `STEAL_DIR`.
2. **Anti-analysis gate.** Debugger → exit; VM (VMware/VBox registry, guest processes, MAC `08:00:27`) → exit; timing Sleep(100) → exit if clock “too fast”.
3. **NanoCore decoys.** `%AppData%\{GUID}\` with `run.dat` / `config.dat`.
4. **Copies & noise.** `tcpmon.exe` (%LocalAppData%), dummy 2 KB `version.dll` in System32, 20 random `.tmp` in `%TEMP%`.
5. **File persistence.** Startup `WindowsUpdate.bat`, cmstp `.inf`, `schtasks MicrosoftWindowsUpdate`, `BootExecute` (if privileged).
6. **UAC bypass.** `cmstp.exe /au` + **fodhelper** (`ms-settings` hijack).
7. **Defense weakening.** PowerShell `Set-MpPreference`; backdoor `net user`.
8. **Mutex + anti-termination.** `NtSetInformationProcess` class **29**; watchdog restarts exe every 10 s.
9. **Spy modules.** Keylogger, webcam (avicap32), mic (PowerShell), Chrome/Edge recovery; clipboard 2 s; screenshots 15 s; stealer every 5 min.
10. **C2.** `SendToC2` HTTP `/log`; poll `/cmd`; reverse shell `:5555`; **60 s** heartbeat.
11. **Propagation.** USB worm, 100× `invoice_N.pdf` (base64 payload), copies `sysupdate.exe` / etc.
12. **Fake ransom.** `RealEncryption` (TestFolder); VSS; AV/Google hosts; note + wallpaper; IFEO; mouse spam; kill TaskMgr.
13. **Infinite loop.** `HEARTBEAT` every minute.

### S1 — Global flow

```mermaid
flowchart TD
  A[Main WinForms] --> B{Anti-debug / VM / timing}
  B -->|hit| X[Environment.Exit 0]
  B -->|OK| C[Persistence Run schtasks BootExecute]
  C --> D[UAC cmstp + fodhelper]
  D --> E[Defender off + WindowsUpdater account]
  E --> F[Mutex Global GUID]
  F --> G[Spy modules + C2 HTTP/TCP]
  G --> H[USB worm + self-replicate]
  H --> I[RealEncryption TestFolder]
  I --> J[Note + wallpaper + VSS + IFEO]
  J --> K[Heartbeat 60s]
```

### S2 — C2 channel (exfil)

```mermaid
flowchart LR
  P[UTF-8 payload] --> X[Cyclic XOR 32 bytes]
  X --> B[Base64]
  B --> G[GET /log?d=...]
  G --> L[Append local cleartext c2.log]
  G --> S[xoilac40.tv:22401]
```

### S3 — “Ransomware” branch

```mermaid
flowchart TD
  R[RealEncryption thread] --> T[Desktop\TestFolder]
  T --> K{Aes key/IV lengths valid?}
  K -->|not in this build| E[empty catch - no .encrypted]
  K -->|lab-fixed keys| F[file.encrypted + delete original]
  N[CreateRansomNotes + wallpaper] --> U[User sees message anyway]
```

---

## Hunting / what the SOC should collect

| Signal | Where to look |
|--------|----------------|
| User-Agent `NanoCore/1.2` | HTTP proxy, C2 web logs |
| GET `:22401/log?d=` + GET `/cmd` | Egress firewall, PCAP |
| Outbound TCP `:5555` | NetFlow / EDR network |
| `C:\ProgramData\WindowsUpdate\` + cleartext `c2.log` | Disk collection, EDR files |
| Mutex `Global\{A1B2C3D4-E5F6-4789-AB0C-1D2E3F4A5B6C}` | Live response, mutex YARA |
| Decoy mutexes `Global\WannaCryMutex` etc. | Same — **do not** map to that family |
| Run `WindowsUpdateService` / `TCP Monitor` | `HKCU\...\Run` |
| Task `MicrosoftWindowsUpdate` (onlogon) | `schtasks /query` |
| Account `WindowsUpdater` | `net user`, Security 4720 |
| `RANSOM_NOTE.txt` + genesis BTC | Desktop, Documents, WORK_DIR |
| IFEO Debugger on taskmgr/regedit | `HKLM\...\Image File Execution Options` |
| USB `SystemHelper.exe` + `autorun.inf` | Removable media |
| Process `tcpmon.exe` copy | `%LocalAppData%` |
| Periodic PowerShell (mic module) | EDR process tree |

Illustrative hunt: DNS/proxy events for `xoilac40.tv` or TLS SNI to the campaign domain.

---

## 1. PE and entry point

| Field | Value |
|-------|--------|
| Type | PE32, GUI, **CLR** (.NET 4.0) |
| Size | 40,448 bytes |
| Machine | i386 |
| ImageBase | `0x00400000` |
| EP RVA | `0x0000B19E` |
| TimeDateStamp | `1797096672` (2026-12-12 UTC — may be forged) |
| Sections | `.text`, `.rsrc`, `.reloc` (3) |

Details: [pe_info.txt](artefacts/pe_info.txt).

Managed entry: `NanoCoreFinal.Program.Main` — ends in `while (true) { SendToC2("HEARTBEAT"); Sleep(60000); }`.

---

## 2. Configuration and init

### 2.1 C2 (`Config.cs`)

```csharp
C2_DOMAIN = "http://xoilac40.tv";  // should be hostname only
// Program hard-codes ports: 22401 (HTTP), 5555 (TCP)
XOR_KEY[i] = (byte)(i ^ 0xAA);     // 32 bytes, public
```

IR note: if network traffic **does not appear** in a sandbox, check the double `http://` bug before assuming dead C2. A recompiled variant may set `C2_DOMAIN = "xoilac40.tv"` only.

### 2.2 `Program` static constructor

- `WORK_DIR` = `C:\ProgramData\WindowsUpdate`
- `ENCRYPTED_EXT` = `.encrypted`
- HiddenTears AES strings (**invalid lengths** for .NET)
- ~4 MB dummy allocation + 800k-char string — memory/file noise at load

---

## 3. Collateral effects

- **Registry:** Run, fake NanoCore, fodhelper `ms-settings`, TaskMgr/Regedit policies, Safe Boot removal, wscsvc/wuauserv, IFEO.
- **Files:** System32 stub `version.dll`, many exe copies, 100 fake PDFs, hosts append for AV/Google.
- **UI:** 800×600 BMP wallpaper, cursor spam, TopMost form blocking Alt+F4.
- **Extracted wallpaper (reconstruction):** [wallpaper_reconstructed.bmp](artefacts/wallpaper_reconstructed.bmp)

---

## 4. Privilege and backdoor account

- **UAC:** cmstp + fodhelper (current exe path).
- **Account:** `net user WindowsUpdater P@ssw0rd123 /add` then `localgroup Administrators WindowsUpdater /add`.

Password is **plaintext in the binary** — RDP/SMB IoC if creation succeeds.

---

## 5. Anti-recovery

| Action | Command / API |
|--------|----------------|
| Shadow copies | `vssadmin delete shadows /all /quiet` |
| Shadow copies | `wmic shadowcopy delete` |
| Safe Mode | Delete `SafeBoot\Minimal` / `Network` |
| System Restore | `DisableSR=1`, `net stop srservice` |
| Firewall | `netsh advfirewall set allprofiles state off` |
| Security Center | `wscsvc` Start=4 + `sc stop wscsvc` |
| Windows Update | `NoAutoUpdate=1`, `sc stop wuauserv` |

---

## 6. Walk / exclusions / file theft

### 6.1 Encryption scope

**Only** `%USERPROFILE%\Desktop\TestFolder` (created if missing), recursive, skips `*.encrypted` and paths containing `RANSOM_NOTE`.

No global extension list for encryption — every file in that folder is a candidate **if** AES initializes.

### 6.2 Stealer extensions (full list)

```
.txt
.doc
.docx
.pdf
.xls
.xlsx
.jpg
.png
.zip
.rar
.kdbx
.wallet
.pem
.key
```

File: [stealer_extensions.txt](artefacts/stealer_extensions.txt). Roots: Desktop, Documents, Downloads — max **5,242,880** bytes per file.

---

## 7. Cryptography

### What is it for?

`RealEncryption` mimics **HiddenTears** (AES-256 claimed in the note, hard-coded key material). For the SOC, **scope** matters: not full-disk ransomware — a demo folder. For the analyst, **invalid key lengths** mean the empty `catch` may abort encryption while the user still sees note + wallpaper.

### Cleaned logic

```csharp
aes.Key = UTF8("HiddenTearsKey123"); // 17 bytes → .NET exception
aes.IV  = UTF8("H1ddenT3ars1v!!");   // 15 bytes → .NET exception
// encrypt → path + ".encrypted" → File.Delete(original)
```

Effective material if lab-fixed (see [aes_hidden_tears_README.txt](artefacts/aes_hidden_tears_README.txt)):

- 16-byte key: `HiddenTearsKey12`
- 16-byte IV: `H1ddenT3ars1v!!` + `0x00 0x00`

IR script for **hypothetical** `.encrypted` files: [decrypt_laboratory_aes.py](artefacts/decrypt_laboratory_aes.py) (`--self-test` without running malware).

**No file footer**, no RSA wrap, no global rename — only appended `.encrypted`.

C2 exfil uses **XOR + Base64**, not AES — [xor_key.bin](artefacts/xor_key.bin).

---

## 8. Ransom note

Dropped as `RANSOM_NOTE.txt`:

```
=== RANSOM NOTE ===
Your files have been encrypted with AES-256.
Pay $1000 BTC to: 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa
```

Address is the **Bitcoin genesis** coinbase (obvious placeholder). Copy: [ransom_note.txt](artefacts/ransom_note.txt).

---

## 9. Timeline (`Main` order)

| Step | Phase |
|------|--------|
| 0–1 | Folders, anti-analysis |
| 2–7 | Decoys, file/registry/schtasks/BootExecute persistence |
| 8–11 | UAC, eventvwr, fodhelper, Defender, backdoor account |
| 13–14 | Mutex, BreakOnTermination, ProcessHollowing demo, watchdog |
| 15–17 | Spy modules, reverse shell, command executor |
| 18–23 | Worm, fake ransom, sabotage, IFEO, nuisance |
| 24 | STARTUP + heartbeat |

---

## 10. IoCs

**Highest-value**

| Signal | Value |
|--------|--------|
| C2 domain | `xoilac40.tv` |
| Ports | `22401` (HTTP), `5555` (TCP shell) |
| User-Agent | `NanoCore/1.2` |
| Primary mutex | `Global\{A1B2C3D4-E5F6-4789-AB0C-1D2E3F4A5B6C}` |
| WORK_DIR | `C:\ProgramData\WindowsUpdate` |
| Note | `RANSOM_NOTE.txt` |
| Backdoor account | `WindowsUpdater` / `P@ssw0rd123` |

**Exhaustive**

| Type | Value |
|------|--------|
| SHA256 | `f8af5b22ca17d357036093993f4eaa5b252bfb021a458575d77171f1fbb46286` |
| SHA1 | `e8751197ad2dd36a071d42741b3bd0149b79408e` |
| MD5 | `276ec7ce3f8e1b247ff762a9f6e49a1a` |
| Assembly | `xoilac40.tv_ransome` |
| Run HKCU | `WindowsUpdateService`, `TCP Monitor` → `tcpmon.exe` |
| Schtasks | `MicrosoftWindowsUpdate` (onlogon) |
| Startup | `WindowsUpdate.bat` |
| USB | `SystemHelper.exe`, `autorun.inf` |
| Copies | `sysupdate.exe`, `winupdate.exe`, `systemhelper.exe`, `startup.exe` |
| Encrypt ext | `.encrypted` |
| AES strings | `HiddenTearsKey123`, `H1ddenT3ars1v!!` |
| Decoy mutexes | [mutexes.txt](artefacts/mutexes.txt) |
| Hosts blocks | [hosts_blocked.txt](artefacts/hosts_blocked.txt) |

---

## 11. MITRE ATT&CK (observed in code)

| ID | Technique | Behavior in this sample |
|----|-----------|-------------------------|
| T1059.003 | Windows Command Shell | Reverse shell `cmd.exe` on TCP 5555; remote `/cmd` |
| T1059.001 | PowerShell | Mic module; `Set-MpPreference` disables Defender |
| T1071.001 | Web Protocols | HTTP GET exfil `/log?d=` |
| T1573.001 | Symmetric Cryptography | XOR `(i^0xAA)` on exfil — not on disk |
| T1486 | Data Encrypted for Impact | AES intended for `Desktop\TestFolder` — **likely broken** |
| T1490 | Inhibit System Recovery | `vssadmin`, `wmic shadowcopy`, DisableSR |
| T1562.001 | Disable or Modify Tools | Defender, firewall, AV hosts, kill TaskMgr |
| T1112 | Modify Registry | Run, IFEO, Safe Boot, fodhelper |
| T1547.001 | Registry Run Keys | `WindowsUpdateService`, `TCP Monitor` |
| T1543.003 | Windows Service | Stop `wscsvc`, `wuauserv`, `srservice` |
| T1547.004 | Winlogon Helper | BootExecute append (attempt) |
| T1053.005 | Scheduled Task | `schtasks` `MicrosoftWindowsUpdate` |
| T1548.002 | Bypass UAC | cmstp, fodhelper |
| T1136.001 | Create Account | Admin `WindowsUpdater` |
| T1056.001 | Keylogging | `KeyloggerModule` WH_KEYBOARD_LL |
| T1115 | Clipboard Data | 2 s poll, `CLIPBOARD:` exfil |
| T1113 | Screen Capture | JPEG every 15 s |
| T1125 | Video Capture | Webcam BMP every 60 s |
| T1123 | Audio Capture | Mic WAV ~5 min |
| T1005 | Data from Local System | Stealer + browsers + Credential Manager |
| T1012 | Query Registry | Remote `reg_get` |
| T1082 | System Information Discovery | WMI CPU/RAM → `SYSINFO:` |
| T1016 | System Network Configuration | `netsh wlan show profiles key=clear` |
| T1091 | Replication Through Removable Media | USB worm |
| T1491.001 | Defacement | Wallpaper + note |
| T1499 | Endpoint Denial of Service | Mouse spam, RealTime priority |
| T1622 | Debugger Evasion | Anti-VM, timing, `IsDebuggerPresent` |
| T1055.012 | Process Hollowing | Demo on `notepad.exe` |
| T1480.001 | Execution Guardrails | Exit on VM/debug |

---

## 12. Screenshots

No **Any.RUN** URL provided — no sandbox captures. Sources: decompile + [strings_ascii.txt](artefacts/strings_ascii.txt).

---

## 13. Deliverables

Short link labels; files under `artefacts/` or `xoilac40.tv_ransome-src/`.

| Group | File | Role |
|--------|---------|------|
| Report | [README.md](README.md) | French version |
| Sample | [xoilac40.tv_ransome.exe](xoilac40.tv_ransome.exe) | CLR binary |
| Source | [Program.cs](xoilac40.tv_ransome-src/NanoCoreFinal/Program.cs) | Main logic |
| Source | [Config.cs](xoilac40.tv_ransome-src/NanoCoreFinal/Config.cs) | C2 + XOR |
| Source | [KeyloggerModule.cs](xoilac40.tv_ransome-src/NanoCoreFinal/KeyloggerModule.cs) | Keyboard hook |
| PE | [pe_info.txt](artefacts/pe_info.txt) | Static triage |
| Strings | [strings_ascii.txt](artefacts/strings_ascii.txt) | PE strings |
| Note | [ransom_note.txt](artefacts/ransom_note.txt) | Note text |
| Crypto | [aes_hidden_tears_README.txt](artefacts/aes_hidden_tears_README.txt) | AES keys / .NET failure |
| Crypto | [decrypt_laboratory_aes.py](artefacts/decrypt_laboratory_aes.py) | Lab `.encrypted` decrypt |
| Crypto | [xor_key.bin](artefacts/xor_key.bin) | Exfil XOR key |
| Crypto | [decode_c2_log.py](artefacts/decode_c2_log.py) | Decode `/log` payloads |
| C2 | [c2_protocol_README.txt](artefacts/c2_protocol_README.txt) | HTTP/TCP protocol |
| Lists | [stealer_extensions.txt](artefacts/stealer_extensions.txt) | Stolen extensions |
| Lists | [hosts_blocked.txt](artefacts/hosts_blocked.txt) | Hosts entries |
| Lists | [mutexes.txt](artefacts/mutexes.txt) | Mutexes |
| Defacement | [wallpaper_reconstructed.bmp](artefacts/wallpaper_reconstructed.bmp) | Reconstructed wallpaper |

---

## 14. References and limits

- Defensive workflow: [AGENTS.md](../AGENTS.md)
- **Not verified:** dynamic execution; live C2 reachability; account / BootExecute / IFEO success (admin rights); real AES encryption; browser DB decryption (Login Data stays DPAPI-protected)
- **Not provided:** Any.RUN sandbox, BTC private key, operational victim decryptor
- Domain `xoilac40.tv`: correlate via WHOIS/DNS/passive DNS outside this static report