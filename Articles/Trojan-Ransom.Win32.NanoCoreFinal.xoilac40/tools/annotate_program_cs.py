#!/usr/bin/env python3
"""Injecte des commentaires de documentation dans NanoCoreFinal/Program.cs."""

from __future__ import annotations

import re
from pathlib import Path

PROGRAM = Path(__file__).resolve().parents[1] / "xoilac40.tv_ransome-src/NanoCoreFinal/Program.cs"

FILE_HEADER = """// =============================================================================
// Program.cs — Point d'entrée du binaire « NanoCoreFinal » (échantillon xoilac40)
// =============================================================================
// AVERTISSEMENT : code malveillant (RAT / stealer / comportements type ransomware).
// Ce fichier est commenté à des fins d'analyse forensique et de recherche en sécurité.
//
// Architecture globale :
//   1. Constructeur statique : chemins, clés AES, mutex, bourrage mémoire/fichier.
//   2. Main() : anti-analyse → persistance → élévation / désactivation AV → mutex
//      → modules espionnage (keylog, webcam, etc.) → C2 → sabotage système / rançon.
//   3. Boucle infinie : heartbeat HTTP vers le serveur de commande (Config.C2_DOMAIN).
//
// C2 (voir Config.cs) : HTTP port 22401 (/log, /cmd), reverse shell TCP 5555.
// Répertoire de travail : C:\\ProgramData\\WindowsUpdate (WORK_DIR).
// =============================================================================
"""

SECTION_AFTER_MOUSE = """
\t// -------------------------------------------------------------------------
\t// Imports Win32 / NTDLL : masquage console, anti-debug, injection, UI, arrêt.
\t// -------------------------------------------------------------------------
"""

SECTION_BEFORE_MAIN = """
\t// =========================================================================
\t// Main — orchestration complète au démarrage
\t// =========================================================================
"""

METHOD_DOCS: dict[str, str] = {
    "Main": """\t/// <summary>
\t/// Point d'entrée [STAThread]. Séquence : création WORK_DIR → anti-debug/VM/timing →
\t/// traces d'installation → copie tcpmon.exe → bruit temp → persistance (Run, Startup,
\t/// schtasks, BootExecute) → bypass UAC (cmstp, fodhelper) → désactivation Defender →
\t/// compte admin local → mutex unique → NtSetInformationProcess(29) → modules parallèles →
\t/// sabotage + rançon → heartbeat C2 toutes les 60 s.
\t/// </summary>""",
    "DetectVM": """\t/// <summary>
\t/// Anti-sandbox / anti-VM : clés registre VMware & VirtualBox, processus invités,
\t/// préfixe MAC 08:00:27 (VirtualBox). Retourne true si environnement virtuel détecté
\t/// (Main quitte alors sans effet visible).
\t/// </summary>""",
    "TimingCheck": """\t/// <summary>
\t/// Anti-analyse par timing : Sleep(100 ms) ; si l'horloge système avance de moins de
\t/// ~5 ms (50 000 unités FILETIME), suspecte un debugger qui accélère l'exécution.
\t/// </summary>""",
    "ProcessHollowing": """\t/// <summary>
\t/// Démo d'injection : lance notepad masqué, alloue de la mémoire exécutable distante,
\t/// y écrit un petit shellcode (mov eax,1 / add eax,100 / ret) et crée un thread distant.
\t/// Notifie le C2 avec TECHNIQUE:ProcessHollowing (souvent à des fins de scoring labo).
\t/// </summary>""",
    "CollectSystemInfo": """\t/// <summary>
\t/// Collecte nom machine, utilisateur, OS, CPU (WMI Win32_Processor), RAM (Win32_OperatingSystem)
\t/// et envoie SYSINFO:&lt;base64&gt; au C2 via SendToC2.
\t/// </summary>""",
    "StartClipboardMonitor": """\t/// <summary>
\t/// Thread infini : lit le presse-papiers (Unicode CF_UNICODETEXT=13 ou CF_TEXT=1) toutes les
\t/// 2 s et envoie CLIPBOARD:&lt;base64&gt; au C2 lors d'un changement.
\t/// </summary>""",
    "StartScreenshotLoop": """\t/// <summary>
\t/// Capture l'écran principal en JPEG toutes les 15 s, envoie SCREENSHOT:&lt;base64&gt; au C2.
\t/// </summary>""",
    "StartStealer": """\t/// <summary>
\t/// Toutes les 5 min : exporte les profils Wi-Fi (netsh wlan show profiles key=clear) puis
\t/// exfiltre des fichiers sensibles (&lt; 5 Mo) depuis Bureau/Documents/Téléchargements
\t/// (extensions .txt, .doc, .wallet, .pem, etc.) via SendFile.
\t/// </summary>""",
    "SendFile": """\t/// <summary>
\t/// Lit un fichier local et l'envoie au C2 : FILE:&lt;nom&gt;:&lt;contenu base64&gt;.
\t/// </summary>""",
    "StartReverseShell": """\t/// <summary>
\t/// Connexion TCP récurrente à Config.C2_DOMAIN:5555 ; relie cmd.exe (stdin/stdout) au socket
\t/// pour un shell distant interactif. Reconnexion après 30 s en cas d'échec.
\t/// </summary>""",
    "StartCommandExecutor": """\t/// <summary>
\t/// Polling HTTP GET http://C2:22401/cmd toutes les 10 s. Commandes textuelles :
\t/// download, browse, tasklist, reg_get, reg_set, shutdown/reboot/lock, ou exécution cmd /c.
\t/// </summary>""",
    "SendToC2": """\t/// <summary>
\t/// Canal d'exfiltration principal : XOR avec Config.GetXorKey(), base64, GET /log?d=...
\t/// User-Agent NanoCore/1.2. Copie locale en clair dans WORK_DIR\\c2.log.
\t/// </summary>""",
    "USBWorm": """\t/// <summary>
\t/// Sur chaque lecteur amovible : copie le binaire en SystemHelper.exe (caché) + autorun.inf.
\t/// </summary>""",
    "CreateBotnetPdfFiles": """\t/// <summary>
\t/// Crée jusqu'à 100 faux fichiers invoice_N.pdf sur Bureau, Documents et %TEMP% contenant
\t/// le payload PE encodé en base64 (leurres / encombrement disque).
\t/// </summary>""",
    "SelfReplicate": """\t/// <summary>
\t/// Copie l'exécutable vers System32\\sysupdate.exe, %AppData%\\winupdate.exe,
\t/// %TEMP%\\systemhelper.exe et dossier Démarrage\\startup.exe.
\t/// </summary>""",
    "RealEncryption": """\t/// <summary>
\t/// Chiffrement AES (HiddenTearsKey123 / H1ddenT3ars1v!!) des fichiers sous
\t/// %USERPROFILE%\\Desktop\\TestFolder (créé si absent). Sortie : &lt;fichier&gt;.encrypted,
\t/// original supprimé. Ignore déjà chiffrés et noms contenant RANSOM_NOTE.
\t/// Note : clé/IV de 17 octets — Aes.Create() .NET peut échouer (catch silencieux).
\t/// </summary>""",
    "BlockGoogleWebsites": """\t/// <summary>
\t/// Ajoute google.com / www.google.com → 127.0.0.1 dans le fichier hosts.
\t/// </summary>""",
    "DeleteShadowCopies": """\t/// <summary>
\t/// Supprime les copies shadow (vssadmin, wmic) pour compliquer la restauration.
\t/// </summary>""",
    "DisableSafeMode": """\t/// <summary>
\t/// Supprime les branches SafeBoot\\Minimal et Network dans le registre.
\t/// </summary>""",
    "DisableRegEditAndTaskManager": """\t/// <summary>
\t/// Policies\\System : DisableRegistryTools et DisableTaskMgr = 1 (HKCU).
\t/// </summary>""",
    "DisableSystemRestore": """\t/// <summary>
\t/// Désactive System Restore via politique DisableSR et arrête srservice.
\t/// </summary>""",
    "ModifyWindowsFirewall": """\t/// <summary>
\t/// Désactive le pare-feu Windows sur tous les profils (netsh advfirewall).
\t/// </summary>""",
    "AccessWindowsCredentialManager": """\t/// <summary>
\t/// Copie les fichiers du dossier Credentials Windows vers STEAL_DIR.
\t/// </summary>""",
    "ReadBrowserData": """\t/// <summary>
\t/// Copie Cookies, Login Data, History, Bookmarks depuis profils Chrome et Edge
\t/// vers STEAL_DIR avec suffixe .stolen.
\t/// </summary>""",
    "DropFileInSystem32": """\t/// <summary>
\t/// Copie le malware en %SystemRoot%\\System32\\sysupdate.exe (attribut caché).
\t/// </summary>""",
    "BlockAntivirusSites": """\t/// <summary>
\t/// Redirige plusieurs domaines AV / VirusTotal vers 127.0.0.1 via hosts.
\t/// </summary>""",
    "CreateMultipleMutexes": """\t/// <summary>
\t/// Crée des mutex Global\\ nommés comme des familles de ransomware connues
\t/// (WannaCry, LockBit, etc.) — probablement pour brouiller l'analyse ou le scoring.
\t/// </summary>""",
    "SetRansomwareWallpaper": """\t/// <summary>
\t/// Génère wall.bmp « YOUR FILES ARE ENCRYPTED! », définit le fond d'écran via le registre
\t/// et SystemParametersInfo (SPI_SETDESKWALLPAPER).
\t/// </summary>""",
    "CreateRansomNotes": """\t/// <summary>
\t/// Dépose RANSOM_NOTE.txt (message BTC factice) sur Bureau, Documents et WORK_DIR.
\t/// </summary>""",
    "PoisonHostsFile": """\t/// <summary>
\t/// Variante / doublon de blocage AV + windowsdefender.com dans hosts.
\t/// </summary>""",
    "ImageFileExecutionOptions": """\t/// <summary>
\t/// IFEO : redirige taskmgr, regedit, msconfig vers ce binaire (Debugger=) au lancement.
\t/// </summary>""",
    "SpamMouse": """\t/// <summary>
\t/// Déplace le curseur aléatoirement (gêne l'utilisateur / analyse comportementale).
\t/// </summary>""",
    "BlockTaskManager": """\t/// <summary>
\t/// Tue taskmgr, procexp, processhacker toutes les 500 ms.
\t/// </summary>""",
    "MonitorAndRestart": """\t/// <summary>
\t/// Watchdog : relance l'exécutable si plus aucun processus du même nom (toutes les 2 s).
\t/// </summary>""",
    "SetHighPriority": """\t/// <summary>
\t/// Priorité RealTime pour le processus courant (privilégie CPU vs autres apps).
\t/// </summary>""",
    "PreventAltF4": """\t/// <summary>
\t/// Thread UI : formulaire TopMost masqué qui intercepte Alt+F4 (KeyCode F4=115).
\t/// </summary>""",
    "DisableWindowsSecurityCenter": """\t/// <summary>
\t/// Désactive le service wscsvc (Start=4, sc stop).
\t/// </summary>""",
    "DisableWindowsUpdate": """\t/// <summary>
\t/// Politique NoAutoUpdate + arrêt du service wuauserv.
\t/// </summary>""",
}

STATIC_CTOR_DOC = """\t/// <summary>
\t/// Initialisation statique : mutex global, WORK_DIR/STEAL_DIR, extension .encrypted,
\t/// clés AES/IV (HiddenTears), tableaux « dummy » (~4 Mo) pour gonfler la taille / bruit,
\t/// écriture temporaire dummy.tmp puis suppression.
\t/// </summary>"""


def insert_method_docs(content: str) -> str:
    for name, doc in METHOD_DOCS.items():
        pattern = rf"^(\t(?:\[STAThread\]\s*\n\t)?(?:public |private )?static .+? {re.escape(name)}\()"
        if not re.search(pattern, content, re.MULTILINE):
            # bool return type
            pattern = rf"^(\tprivate static bool {re.escape(name)}\()"
        m = re.search(pattern, content, re.MULTILINE)
        if not m:
            print(f"WARN: method not found: {name}")
            continue
        start = m.start()
        before = content[:start]
        if doc.strip() in before[-800:]:
            continue
        content = before + doc + "\n" + content[start:]
    return content


def main() -> None:
    text = PROGRAM.read_text(encoding="utf-8")
    if "AVERTISSEMENT : code malveillant" in text:
        print("Already annotated.")
        return

    # File header after usings
    text = text.replace(
        "using Microsoft.Win32;\n\nnamespace NanoCoreFinal;",
        "using Microsoft.Win32;\n\n" + FILE_HEADER + "\nnamespace NanoCoreFinal;",
    )

    # Class-level doc
    text = text.replace(
        "internal class Program\n{",
        "/// <summary>Classe principale regroupant persistance, C2, vol de données et sabotage.</summary>\ninternal class Program\n{",
    )

    # Constants block
    text = text.replace(
        "\tprivate const int SW_HIDE = 0;",
        "\t// --- Constantes Win32 (affichage, mémoire distante, arrêt système, fond d'écran) ---\n\tprivate const int SW_HIDE = 0;",
    )

    # Static fields
    text = text.replace(
        "\tprivate static readonly string MUTEX;",
        "\t// --- État global (initialisé dans le constructeur statique) ---\n\tprivate static readonly string MUTEX;",
    )

    # P/Invoke section
    text = text.replace(
        "\t[DllImport(\"user32.dll\")]\n\tprivate static extern bool ShowWindow",
        SECTION_AFTER_MOUSE.strip()
        + "\n\n\t[DllImport(\"user32.dll\")]\n\tprivate static extern bool ShowWindow",
    )

    # Static ctor
    text = text.replace("\tstatic Program()\n\t{", STATIC_CTOR_DOC + "\n\tstatic Program()\n\t{")

    text = insert_method_docs(text)

    # Main phase comments
    main_replacements = [
        (
            "\t\ttry\n\t\t{\n\t\t\tDirectory.CreateDirectory(WORK_DIR);",
            "\t\t// Phase 0 : répertoires de travail et stockage des données volées\n\t\ttry\n\t\t{\n\t\t\tDirectory.CreateDirectory(WORK_DIR);",
        ),
        (
            "\t\tif (IsDebuggerPresent() || Debugger.IsAttached)\n\t\t{\n\t\t\tEnvironment.Exit(0);\n\t\t}\n\t\tif (DetectVM())",
            "\t\t// Phase 1 : anti-analyse (sortie immédiate si sandbox / debug / VM)\n\t\tif (IsDebuggerPresent() || Debugger.IsAttached)\n\t\t{\n\t\t\tEnvironment.Exit(0);\n\t\t}\n\t\tif (DetectVM())",
        ),
        (
            "\t\tstring folderPath = Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);",
            "\t\t// Phase 2 : faux artefacts d'installation NanoCore dans %AppData%\\{GUID}\n\t\tstring folderPath = Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);",
        ),
        (
            "\t\tstring exePath = Assembly.GetEntryAssembly().Location;",
            "\t\t// Phase 3 : chemins de copie (tcpmon.exe), version.dll factice, bruit dans %TEMP%\n\t\tstring exePath = Assembly.GetEntryAssembly().Location;",
        ),
        (
            "\t\tstring folderPath3 = Environment.GetFolderPath(Environment.SpecialFolder.Startup);",
            "\t\t// Phase 4 : persistance fichiers (Startup .bat, .inf cmstp, logs WORK_DIR)\n\t\tstring folderPath3 = Environment.GetFolderPath(Environment.SpecialFolder.Startup);",
        ),
        (
            "\t\ttry\n\t\t{\n\t\t\tRegistry.SetValue(\"HKEY_CURRENT_USER\\\\Software\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Run\"",
            "\t\t// Phase 5 : persistance registre Run + clés NanoCore\n\t\ttry\n\t\t{\n\t\t\tRegistry.SetValue(\"HKEY_CURRENT_USER\\\\Software\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Run\"",
        ),
        (
            "\t\ttry\n\t\t{\n\t\t\tProcess.Start(\"schtasks\"",
            "\t\t// Phase 6 : tâche planifiée à l'ouverture de session\n\t\ttry\n\t\t{\n\t\t\tProcess.Start(\"schtasks\"",
        ),
        (
            "\t\ttry\n\t\t{\n\t\t\tusing RegistryKey registryKey = Registry.LocalMachine.OpenSubKey(\"SYSTEM\\\\CurrentControlSet\\\\Control\\\\Session Manager\"",
            "\t\t// Phase 7 : BootExecute (démarrage très tôt — souvent refusé sans admin)\n\t\ttry\n\t\t{\n\t\t\tusing RegistryKey registryKey = Registry.LocalMachine.OpenSubKey(\"SYSTEM\\\\CurrentControlSet\\\\Control\\\\Session Manager\"",
        ),
        (
            "\t\ttry\n\t\t{\n\t\t\tProcess.Start(\"cmstp.exe\"",
            "\t\t// Phase 8 : bypass UAC via profil CMSTP (.inf)\n\t\ttry\n\t\t{\n\t\t\tProcess.Start(\"cmstp.exe\"",
        ),
        (
            "\t\ttry\n\t\t{\n\t\t\tProcess.Start(\"eventvwr.exe\");",
            "\t\t// Phase 9 : eventvwr (souvent chaîné à une technique de hijack dans d'autres variants)\n\t\ttry\n\t\t{\n\t\t\tProcess.Start(\"eventvwr.exe\");",
        ),
        (
            "\t\ttry\n\t\t{\n\t\t\tRegistry.SetValue(\"HKEY_CURRENT_USER\\\\Software\\\\Classes\\\\ms-settings",
            "\t\t// Phase 10 : bypass UAC fodhelper (ms-settings hijack)\n\t\ttry\n\t\t{\n\t\t\tRegistry.SetValue(\"HKEY_CURRENT_USER\\\\Software\\\\Classes\\\\ms-settings",
        ),
        (
            "\t\ttry\n\t\t{\n\t\t\tProcess process = new Process();\n\t\t\tprocess.StartInfo.FileName = \"powershell.exe\";",
            "\t\t// Phase 11 : désactivation Microsoft Defender (Set-MpPreference)\n\t\ttry\n\t\t{\n\t\t\tProcess process = new Process();\n\t\t\tprocess.StartInfo.FileName = \"powershell.exe\";",
        ),
        (
            "\t\ttry\n\t\t{\n\t\t\tProcess process = new Process();\n\t\t\tprocess.StartInfo.FileName = \"net.exe\";",
            "\t\t// Phase 12 : création compte backdoor WindowsUpdater (administrateurs)\n\t\ttry\n\t\t{\n\t\t\tProcess process = new Process();\n\t\t\tprocess.StartInfo.FileName = \"net.exe\";",
        ),
        (
            "\t\tbool createdNew;\n\t\tusing (new Mutex(initiallyOwned: true, MUTEX, out createdNew))",
            "\t\t// Phase 13 : instance unique (mutex Global) — seconde copie quitte ici\n\t\tbool createdNew;\n\t\tusing (new Mutex(initiallyOwned: true, MUTEX, out createdNew))",
        ),
        (
            "\t\tint info = 1;\n\t\tNtSetInformationProcess",
            "\t\t// Phase 14 : ProcessBreakOnTermination (classe 29) + signalement techniques au C2\n\t\tint info = 1;\n\t\tNtSetInformationProcess",
        ),
        (
            "\t\tProcessHollowing();\n\t\tnew Thread(() =>",
            "\t\tProcessHollowing();\n\t\t// Watchdog processus (relance exePath toutes les 10 s)\n\t\tnew Thread(() =>",
        ),
        (
            "\t\tCollectSystemInfo();\n\t\tnew KeyloggerModule().Start();",
            "\t\t// Phase 15 : modules d'espionnage (classes séparées dans le projet)\n\t\tCollectSystemInfo();\n\t\tnew KeyloggerModule().Start();",
        ),
        (
            "\t\tStartClipboardMonitor();\n\t\tStartScreenshotLoop();\n\t\tStartStealer();",
            "\t\t// Phase 16 : surveillance locale + exfiltration fichiers / Wi-Fi\n\t\tStartClipboardMonitor();\n\t\tStartScreenshotLoop();\n\t\tStartStealer();",
        ),
        (
            "\t\tStartReverseShell();\n\t\tStartCommandExecutor();",
            "\t\t// Phase 17 : contrôle à distance (shell TCP + commandes HTTP)\n\t\tStartReverseShell();\n\t\tStartCommandExecutor();",
        ),
        (
            "\t\tUSBWorm();\n\t\tCreateBotnetPdfFiles();\n\t\tSelfReplicate();",
            "\t\t// Phase 18 : propagation (USB, PDF leurres, copies multiples)\n\t\tUSBWorm();\n\t\tCreateBotnetPdfFiles();\n\t\tSelfReplicate();",
        ),
        (
            "\t\tRealEncryption();\n\t\tBlockGoogleWebsites();\n\t\tDeleteShadowCopies();",
            "\t\t// Phase 19 : rançon (TestFolder) + sabotage récupération / recherche\n\t\tRealEncryption();\n\t\tBlockGoogleWebsites();\n\t\tDeleteShadowCopies();",
        ),
        (
            "\t\tDisableSafeMode();\n\t\tDisableRegEditAndTaskManager();",
            "\t\t// Phase 20 : verrouillage administration Windows\n\t\tDisableSafeMode();\n\t\tDisableRegEditAndTaskManager();",
        ),
        (
            "\t\tAccessWindowsCredentialManager();\n\t\tReadBrowserData();",
            "\t\t// Phase 21 : vol d'identifiants (Credential Manager + navigateurs)\n\t\tAccessWindowsCredentialManager();\n\t\tReadBrowserData();",
        ),
        (
            "\t\tBlockAntivirusSites();\n\t\tCreateMultipleMutexes();",
            "\t\t// Phase 22 : obstruction AV, mutex leurre, UI rançon\n\t\tBlockAntivirusSites();\n\t\tCreateMultipleMutexes();",
        ),
        (
            "\t\tSpamMouse();\n\t\tBlockTaskManager();",
            "\t\t// Phase 23 : nuisance utilisateur + empêchement outils système\n\t\tSpamMouse();\n\t\tBlockTaskManager();",
        ),
        (
            "\t\tSendToC2(\"STARTUP:\"",
            "\t\t// Phase 24 : annonce au C2 puis boucle heartbeat\n\t\tSendToC2(\"STARTUP:\"",
        ),
    ]
    for old, new in main_replacements:
        if old not in text:
            print(f"WARN: Main snippet missing: {old[:50]}...")
        else:
            text = text.replace(old, new, 1)

    # Inline comments in RealEncryption loop
    text = text.replace(
        "\t\t\t\tstring path = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), \"TestFolder\");",
        "\t\t\t\t// Cible de démo/labo : uniquement Desktop\\TestFolder (pas tout le disque)\n\t\t\t\tstring path = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), \"TestFolder\");",
    )

    PROGRAM.write_text(text, encoding="utf-8")
    print(f"Annotated {PROGRAM}")


if __name__ == "__main__":
    main()