# xoilac40.tv (NanoCoreFinal) : RAT .NET multi-capacités, fausse rançon HiddenTears et C2 `xoilac40.tv`

Langue : Français | English version: [README_EN.md](README_EN.md)

**Sample :** `xoilac40.tv_ransome.exe`  
**Famille / style :** binaire de type **NanoCore** (namespace `NanoCoreFinal`, User-Agent `NanoCore/1.2`) — stealer / RAT + scénario ransomware **cosmétique**  
**Dossier :** `Trojan-Ransom.Win32.NanoCoreFinal.xoilac40` — provenance archive `261212-v8hdrsde35_pw_infected` (mot de passe / jeu d’échantillons)  
**Marqueurs visibles :** `RANSOM_NOTE.txt`, fond d’écran `wall.bmp`, extension cible `.encrypted` (portée **TestFolder** uniquement)  
**Sources :** PE CLR + décompil ILSpy (`xoilac40.tv_ransome-src/`) — **pas d’exécution** sur l’hôte d’analyse

Malgré le nom de fichier « ransome », le code est un **client .NET WinForms** qui enchaîne persistance agressive, vol de données, C2 HTTP/TCP, propagation USB et **nuisances type locker** (hosts, VSS, IFEO). Le bloc « chiffrement » reprend des constantes **HiddenTears** mais, dans **ce** build, il ne peut probablement **pas** chiffrer à cause de clés AES de longueur invalide — tout en laissant note, wallpaper et mutex leurre pour tromper l’analyse automatique.

> Analyse **défensive / IR**. Binaire **non exécuté** localement. **Pas de clé privée** opérateur ; clés AES embarquées = matériel de labo, pas un programme de rançon industriel.

---

## TL;DR

- **PE32 .NET 4.0 GUI**, 40 448 octets, assembly `xoilac40.tv_ransome`, 3 sections CLR. Hashes : voir §10.
- **Porte d’entrée :** aucun mot de passe — sortie immédiate si **debugger**, **VM** (VMware/VBox) ou **timing check** échoue (`IsDebuggerPresent`, `DetectVM`, `TimingCheck`).
- **C2 embarqué :** domaine **`xoilac40.tv`**, HTTP **22401** (`/log`, `/cmd`), reverse shell TCP **5555**. Bug de config : `C2_DOMAIN = "http://xoilac40.tv"` alors que le code préfixe encore `http://` → URLs **mal formées** et hostname TCP invalide **dans l’état décompilé**.
- **Exfil :** XOR déterministe `(i ^ 0xAA)` + Base64 en GET ; copie **en clair** dans `C:\ProgramData\WindowsUpdate\c2.log`. User-Agent **`NanoCore/1.2`**.
- **Impact réel :** keylog, screenshots 15 s, presse-papiers, webcam/micro, Wi-Fi (`netsh`), fichiers Bureau/Documents/Téléchargements (&lt; 5 Mo), Chrome/Edge, Credential Manager → dossier `Stolen\` + C2.
- **« Ransom » :** AES sur `%USERPROFILE%\Desktop\TestFolder` seulement ; clés **17 / 15 octets** → `Aes.Create()` .NET échoue (catch vide) — **chiffrement probablement inopérant**. Note BTC **factice** (genèse block).
- **Persistance / latéral :** Run `WindowsUpdateService`, `tcpmon.exe`, schtasks `MicrosoftWindowsUpdate`, BootExecute, IFEO sur `taskmgr`/`regedit`/`msconfig`, USB `SystemHelper.exe` + `autorun.inf`, compte **`WindowsUpdater` / `P@ssw0rd123`**.
- **Anti-recovery / gêne :** `vssadmin` / `wmic shadowcopy`, Safe Mode, Regedit/TaskMgr, pare-feu off, Defender `Set-MpPreference`, mutex **`Global\{A1B2C3D4-…}`** + leurres WannaCry/LockBit/Ryuk/REvil.

---

## 0. Synthèse code ↔ ce qu’un SOC verrait

- **Runtime .NET / WinForms**
  → `file` : PE32 GUI, Mono/.Net assembly ; `mscoree` ; projet `net40` + `UseWindowsForms`

- **Mutex instance unique** `Global\{A1B2C3D4-E5F6-4789-AB0C-1D2E3F4A5B6C}`
  → [mutexes.txt](artefacts/mutexes.txt) ; seconde copie quitte après `Main` phase 13

- **Répertoire de travail** `C:\ProgramData\WindowsUpdate` + `Stolen\`
  → `install.log`, `c2.log`, `keylog.txt` (keylogger), `wall.bmp`

- **C2 / réseau**
  → [c2_protocol_README.txt](artefacts/c2_protocol_README.txt) ; décodeur [decode_c2_log.py](artefacts/decode_c2_log.py)

- **Note** `RANSOM_NOTE.txt` (3 emplacements)
  → [ransom_note.txt](artefacts/ransom_note.txt)

- **Wallpaper** « YOUR FILES ARE ENCRYPTED! »
  → généré à l’exécution ; reconstruction [wallpaper_reconstructed.bmp](artefacts/wallpaper_reconstructed.bmp)

- **Extension** `.encrypted` (HiddenTears)
  → [aes_hidden_tears_README.txt](artefacts/aes_hidden_tears_README.txt) — **échec crypto probable** sur build actuel

- **Sources décompilées**
  → [Program.cs](xoilac40.tv_ransome-src/NanoCoreFinal/Program.cs), [Config.cs](xoilac40.tv_ransome-src/NanoCoreFinal/Config.cs)

---

## 0bis. Chaîne d’attaque et schémas

Toutes les étapes ci-dessous sont **lues dans le décompil** — **non observées live** (pas d’exécution du sample).

1. **Entry `Main` [STAThread].** Création `WORK_DIR` / `STEAL_DIR`.
2. **Gate anti-analyse.** Debugger → exit ; VM (registre VMware/VBox, processus invités, MAC `08:00:27`) → exit ; timing Sleep(100) → exit si horloge « trop rapide ».
3. **Leurres NanoCore.** Dossier `%AppData%\{GUID}\` avec `run.dat` / `config.dat`.
4. **Copies & bruit.** `tcpmon.exe` (%LocalAppData%), `version.dll` factice 2 Ko dans System32, 20 fichiers `.tmp` aléatoires dans `%TEMP%`.
5. **Persistance fichiers.** Startup `WindowsUpdate.bat`, `.inf` cmstp, `schtasks MicrosoftWindowsUpdate`, `BootExecute` (si droits).
6. **Bypass UAC.** `cmstp.exe /au` + **fodhelper** (`ms-settings` hijack).
7. **Affaiblissement défense.** PowerShell `Set-MpPreference` (3 désactivations) ; compte admin backdoor `net user`.
8. **Mutex + anti-termination.** `NtSetInformationProcess` classe **29** (BreakOnTermination) ; watchdog relance l’exe toutes les 10 s.
9. **Modules espionnage.** Keylogger, webcam (avicap32), micro (PowerShell), password recovery Chrome/Edge ; clipboard 2 s ; screenshots 15 s ; stealer 5 min.
10. **C2.** `SendToC2` HTTP `/log` ; poll `/cmd` ; reverse shell `:5555` ; heartbeat **60 s**.
11. **Propagation.** USB worm, 100× `invoice_N.pdf` (payload base64), copies `sysupdate.exe` / `winupdate.exe` / etc.
12. **Fausse rançon.** `RealEncryption` (TestFolder) ; VSS ; hosts AV + Google ; note + wallpaper ; IFEO ; spam souris ; kill TaskMgr.
13. **Boucle infinie.** `HEARTBEAT` chaque minute.

### S1 — Flux global

```mermaid
flowchart TD
  A[Main WinForms] --> B{Anti-debug / VM / timing}
  B -->|détecté| X[Environment.Exit 0]
  B -->|OK| C[Persistance Run schtasks BootExecute]
  C --> D[UAC cmstp + fodhelper]
  D --> E[Defender off + compte WindowsUpdater]
  E --> F[Mutex Global GUID]
  F --> G[Modules spy + C2 HTTP/TCP]
  G --> H[USB worm + self-replicate]
  H --> I[RealEncryption TestFolder]
  I --> J[Note + wallpaper + VSS + IFEO]
  J --> K[Heartbeat 60s]
```

### S2 — Canal C2 (exfil)

```mermaid
flowchart LR
  P[Payload UTF-8] --> X[XOR cyclique 32 octets]
  X --> B[Base64]
  B --> G[GET /log?d=...]
  G --> L[Append c2.log local clair]
  G --> S[Serveur xoilac40.tv:22401]
```

### S3 — Branche « ransomware »

```mermaid
flowchart TD
  R[RealEncryption thread] --> T[Desktop\TestFolder]
  T --> K{Aes.Create Key IV longueurs OK?}
  K -->|non dans ce build| E[catch vide - pas de .encrypted]
  K -->|labo corrigé| F[fichier.encrypted + delete original]
  N[CreateRansomNotes + wallpaper] --> U[Utilisateur voit message]
```

---

## Hunting / ce que le SOC collecte

| Signal | Où le chercher |
|--------|----------------|
| User-Agent `NanoCore/1.2` | Proxy HTTP, logs IIS/nginx côté C2 |
| GET `:22401/log?d=` + GET `/cmd` | Firewall egress, PCAP |
| Connexion TCP sortante `:5555` | NetFlow / EDR réseau |
| Dossier `C:\ProgramData\WindowsUpdate\` + `c2.log` en clair | Collecte disque, EDR fichiers |
| Mutex `Global\{A1B2C3D4-E5F6-4789-AB0C-1D2E3F4A5B6C}` | Live response, YARA mutex |
| Mutex leurres `Global\WannaCryMutex` etc. | Même source — **ne pas** conclure à la famille |
| Run `WindowsUpdateService` / `TCP Monitor` | `HKCU\...\Run` |
| Tâche `MicrosoftWindowsUpdate` (onlogon) | `schtasks /query` |
| Compte `WindowsUpdater` | `net user`, Security EV 4720 |
| `RANSOM_NOTE.txt` + BTC genèse | Bureau, Documents, WORK_DIR |
| IFEO Debugger sur taskmgr/regedit | `HKLM\...\Image File Execution Options` |
| USB `SystemHelper.exe` + `autorun.inf` | Media amovible |
| Processus `tcpmon.exe` copie locale | `%LocalAppData%` |
| PowerShell périodique (micro module) | EDR process tree |

Requête Sigma illustrative (adapter index) : événements DNS ou proxy contenant `xoilac40.tv` **ou** JA3/SNI associé au domaine de campagne.

---

## 1. PE et point d’entrée

| Champ | Valeur |
|-------|--------|
| Type | PE32, GUI, **CLR** (.NET 4.0) |
| Taille | 40 448 octets |
| Machine | i386 |
| ImageBase | `0x00400000` |
| EP RVA | `0x0000B19E` |
| TimeDateStamp | `1797096672` (2026-12-12 UTC — peut être forgé) |
| Sections | `.text`, `.rsrc`, `.reloc` (3) |

Détail : [pe_info.txt](artefacts/pe_info.txt).

Point d’entrée managé : `NanoCoreFinal.Program.Main` — console masquée possible via `ShowWindow` sur fenêtre console si présente. Le thread principal finit dans une boucle `while (true) { SendToC2("HEARTBEAT"); Sleep(60000); }`.

---

## 2. Configuration et init

### 2.1 C2 (`Config.cs`)

```csharp
C2_DOMAIN = "http://xoilac40.tv";  // devrait être hostname seul
// Ports utilisés en dur dans Program.cs : 22401 (HTTP), 5555 (TCP)
XOR_KEY[i] = (byte)(i ^ 0xAA);     // 32 octets, public
```

Conséquence IR : si le trafic réseau **n’apparaît pas** sur un labo, vérifier d’abord le bug `http://http://` avant de conclure à un C2 mort. Une variante recompilée peut corriger uniquement `C2_DOMAIN = "xoilac40.tv"`.

### 2.2 Constructeur statique `Program`

- `WORK_DIR` = `C:\ProgramData\WindowsUpdate`
- `ENCRYPTED_EXT` = `.encrypted`
- `AES_KEY` / `AES_IV` = chaînes HiddenTears (**longueurs invalides** pour .NET)
- Bourrage ~4 Mo (`_dummyLarge`) + chaîne 800k caractères — gonfle mémoire / I/O au chargement

---

## 3. Effets collatéraux (hôte)

- **Registre :** Run, NanoCore faux, fodhelper `ms-settings`, Policies TaskMgr/Regedit, Safe Boot supprimé, wscsvc/wuauserv, IFEO.
- **Fichiers :** `version.dll` dans System32 (stub), multiples copies de l’exe, 100 faux PDF, hosts append AV/Google.
- **UI :** wallpaper BMP 800×600, curseur spam, formulaire TopMost bloquant Alt+F4.
- **Wallpaper extrait (reconstruction)** : [wallpaper_reconstructed.bmp](artefacts/wallpaper_reconstructed.bmp)

---

## 4. Élévation et compte backdoor

- **UAC :** cmstp + fodhelper (chemins exe courant).
- **Compte :** `net user WindowsUpdater P@ssw0rd123 /add` puis `localgroup Administrators WindowsUpdater /add`.

Mot de passe **en clair dans le binaire** — IoC de connexion RDP/SMB si le compte est créé avec succès.

---

## 5. Anti-recovery

| Action | Commande / API |
|--------|----------------|
| Shadow copies | `vssadmin delete shadows /all /quiet` |
| Shadow copies | `wmic shadowcopy delete` |
| Safe Mode | Suppression clés `SafeBoot\Minimal` / `Network` |
| System Restore | `DisableSR=1`, `net stop srservice` |
| Pare-feu | `netsh advfirewall set allprofiles state off` |
| Security Center | `wscsvc` Start=4 + `sc stop wscsvc` |
| Windows Update | `NoAutoUpdate=1`, `sc stop wuauserv` |

---

## 6. Walk / exclusions / vol de fichiers

### 6.1 Chiffrement (portée)

**Uniquement** `%USERPROFILE%\Desktop\TestFolder` (créé si absent), récursif, ignore `*.encrypted` et chemins contenant `RANSOM_NOTE`.

Pas de liste d’extensions globale — tout fichier dans ce dossier est candidat **si** AES initialise.

### 6.2 Stealer périodique (extensions complètes)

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

Liste : [stealer_extensions.txt](artefacts/stealer_extensions.txt). Racines : Desktop, Documents, Downloads — taille max **5 242 880** octets par fichier.

---

## 7. Crypto

### À quoi ça sert ?

Le module `RealEncryption` imite une famille **HiddenTears** (AES-256 annoncé dans la note, clés en dur dans le static ctor). Pour un SOC, l’important est la **portée** : ce n’est **pas** un locker full-disk ; c’est un dossier de démo. Pour un analyste, la **longueur de clé** invalide signifie que le `catch` vide peut tout avorter — les victimes voient quand même note + wallpaper.

### Code net (logique)

```csharp
aes.Key = UTF8("HiddenTearsKey123"); // 17 bytes → exception .NET
aes.IV  = UTF8("H1ddenT3ars1v!!");   // 15 bytes → exception .NET
// encrypt → write path + ".encrypted" → File.Delete(original)
```

Matériel effectif si correction labo (voir [aes_hidden_tears_README.txt](artefacts/aes_hidden_tears_README.txt)) :

- Clé 16 octets : `HiddenTearsKey12`
- IV 16 octets : `H1ddenT3ars1v!!` + `0x00 0x00`

Script IR pour fichiers **hypothétiques** `.encrypted` : [decrypt_laboratory_aes.py](artefacts/decrypt_laboratory_aes.py) (`--self-test` sans malware).

**Pas de footer fichier**, pas de wrap RSA, pas de renommage globale — extension accolée `.encrypted` seulement.

Exfil C2 : **XOR + Base64**, pas AES — [xor_key.bin](artefacts/xor_key.bin).

---

## 8. Note de rançon

Texte déposé en `RANSOM_NOTE.txt` :

```
=== RANSOM NOTE ===
Your files have been encrypted with AES-256.
Pay $1000 BTC to: 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa
```

L’adresse est le **premier coinbase Bitcoin** (placeholder évident). Copie : [ransom_note.txt](artefacts/ransom_note.txt).

---

## 9. Timeline (ordre dans `Main`)

| Ordre | Phase |
|-------|--------|
| 0–1 | Dossiers, anti-analyse |
| 2–7 | Leurres, persistance fichiers/registre/schtasks/BootExecute |
| 8–11 | UAC, eventvwr, fodhelper, Defender, compte backdoor |
| 13–14 | Mutex, BreakOnTermination, ProcessHollowing démo, watchdog |
| 15–17 | Modules spy, reverse shell, command executor |
| 18–23 | Worm, fausse rançon, sabotage, IFEO, nuisance |
| 24 | STARTUP + heartbeat |

---

## 10. IoCs

**Highest-value**

| Signal | Valeur |
|--------|--------|
| Domaine C2 | `xoilac40.tv` |
| Ports | `22401` (HTTP), `5555` (TCP shell) |
| User-Agent | `NanoCore/1.2` |
| Mutex principal | `Global\{A1B2C3D4-E5F6-4789-AB0C-1D2E3F4A5B6C}` |
| WORK_DIR | `C:\ProgramData\WindowsUpdate` |
| Note | `RANSOM_NOTE.txt` |
| Compte backdoor | `WindowsUpdater` / `P@ssw0rd123` |

**Exhaustif**

| Type | Valeur |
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
| Extension chiffre | `.encrypted` |
| Clés AES (strings) | `HiddenTearsKey123`, `H1ddenT3ars1v!!` |
| Mutex leurres | voir [mutexes.txt](artefacts/mutexes.txt) |
| Hosts blocks | [hosts_blocked.txt](artefacts/hosts_blocked.txt) |

---

## 11. MITRE ATT&CK (comportement observé dans le code)

| ID | Technique | Comportement dans ce sample |
|----|-----------|-------------------------------|
| T1059.003 | Windows Command Shell | Reverse shell `cmd.exe` sur TCP 5555 ; exécution `/cmd` distante |
| T1059.001 | PowerShell | Micro module ; `Set-MpPreference` désactive Defender |
| T1071.001 | Web Protocols | Exfil HTTP GET `/log?d=` |
| T1573.001 | Symmetric Cryptography | XOR `(i^0xAA)` sur exfil — pas sur disque |
| T1486 | Data Encrypted for Impact | AES prévu sur `Desktop\TestFolder` — **probablement cassé** (clés invalides) |
| T1490 | Inhibit System Recovery | `vssadmin`, `wmic shadowcopy`, DisableSR |
| T1562.001 | Disable or Modify Tools | Defender, pare-feu, hosts AV, kill TaskMgr |
| T1112 | Modify Registry | Run, IFEO, Safe Boot, fodhelper |
| T1547.001 | Registry Run Keys | `WindowsUpdateService`, `TCP Monitor` |
| T1543.003 | Windows Service | Stop `wscsvc`, `wuauserv`, `srservice` |
| T1547.004 | Winlogon Helper | BootExecute append (tentative) |
| T1053.005 | Scheduled Task | `schtasks` `MicrosoftWindowsUpdate` |
| T1548.002 | Bypass UAC | cmstp, fodhelper |
| T1136.001 | Create Account | `WindowsUpdater` administrateur |
| T1056.001 | Keylogging | `KeyloggerModule` WH_KEYBOARD_LL |
| T1115 | Clipboard Data | Poll 2 s, exfil `CLIPBOARD:` |
| T1113 | Screen Capture | JPEG 15 s |
| T1125 | Video Capture | Webcam BMP 60 s |
| T1123 | Audio Capture | Micro WAV ~5 min |
| T1005 | Data from Local System | Stealer + navigateurs + Credential Manager |
| T1012 | Query Registry | Commande distante `reg_get` |
| T1082 | System Information Discovery | WMI CPU/RAM → `SYSINFO:` |
| T1016 | System Network Configuration | `netsh wlan show profiles key=clear` |
| T1091 | Replication Through Removable Media | USB worm |
| T1491.001 | Defacement | Wallpaper + note |
| T1499 | Endpoint Denial of Service | Spam souris, priorité RealTime |
| T1622 | Debugger Evasion | Anti-VM, timing, `IsDebuggerPresent` |
| T1055.012 | Process Hollowing | Démo sur `notepad.exe` (shellcode minimal) |
| T1480.001 | Execution Guardrails | Exit si VM/debug |

---

## 12. Captures

Pas d’URL **Any.RUN** fournie — pas de captures sandbox. Sources : décompil + [strings_ascii.txt](artefacts/strings_ascii.txt).

---

## 13. Fichiers produits

Libellés courts (cliquables) ; chemins sous `artefacts/` ou `xoilac40.tv_ransome-src/`.

| Groupe | Fichier | Rôle |
|--------|---------|------|
| Rapport | [README_EN.md](README_EN.md) | Version anglaise |
| Sample | [xoilac40.tv_ransome.exe](xoilac40.tv_ransome.exe) | Binaire CLR |
| Source | [Program.cs](xoilac40.tv_ransome-src/NanoCoreFinal/Program.cs) | Logique principale |
| Source | [Config.cs](xoilac40.tv_ransome-src/NanoCoreFinal/Config.cs) | C2 + XOR |
| Source | [KeyloggerModule.cs](xoilac40.tv_ransome-src/NanoCoreFinal/KeyloggerModule.cs) | Hook clavier |
| PE | [pe_info.txt](artefacts/pe_info.txt) | Triage statique |
| Strings | [strings_ascii.txt](artefacts/strings_ascii.txt) | Strings PE |
| Note | [ransom_note.txt](artefacts/ransom_note.txt) | Texte note |
| Crypto | [aes_hidden_tears_README.txt](artefacts/aes_hidden_tears_README.txt) | Clés AES / échec .NET |
| Crypto | [decrypt_laboratory_aes.py](artefacts/decrypt_laboratory_aes.py) | Déchiffrement labo `.encrypted` |
| Crypto | [xor_key.bin](artefacts/xor_key.bin) | Clé XOR exfil |
| Crypto | [decode_c2_log.py](artefacts/decode_c2_log.py) | Décode payloads `/log` |
| C2 | [c2_protocol_README.txt](artefacts/c2_protocol_README.txt) | Protocole HTTP/TCP |
| Listes | [stealer_extensions.txt](artefacts/stealer_extensions.txt) | Extensions volées |
| Listes | [hosts_blocked.txt](artefacts/hosts_blocked.txt) | Entrées hosts |
| Listes | [mutexes.txt](artefacts/mutexes.txt) | Mutex |
| Defacement | [wallpaper_reconstructed.bmp](artefacts/wallpaper_reconstructed.bmp) | Fond d’écran reconstitué |

---

## 14. Références et limites

- Workflow défensif : [AGENTS.md](../AGENTS.md)
- **Non vérifié :** exécution dynamique ; connectivité C2 réelle ; succès création compte / BootExecute / IFEO (droits admin requis) ; chiffrement AES effectif ; déchiffrement navigateurs (Login Data reste protégé DPAPI côté OS)
- **Non fourni :** sandbox Any.RUN, clé privée BTC, decryptor opérationnel pour victimes
- Domaine `xoilac40.tv` : corréler WHOIS/DNS/passive DNS hors scope de ce rapport statique