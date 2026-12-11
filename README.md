# DaCapyMic 1.0

**Your microphone. Your settings. Your control.**

[German version below / Deutsche Version weiter unten](#deutsche-version)

DaCapyMic is a personal, non-commercial hobby project for real-time microphone noise suppression and audio processing on Windows. It does not require an NVIDIA GPU.

## Why DaCapyMic?

If you use an AMD or Intel graphics card, you are often left out when it comes to tools like NVIDIA Broadcast, which requires a compatible NVIDIA RTX GPU. As an AMD user, I found that frustrating. Good microphone noise suppression should not depend on the brand of your graphics card.

I originally just wanted a simple noise suppression tool for my microphone. However, I had some rather specific wishes regarding controls, audio filters, latency, appearance and Windows integration. So I decided to adapt CapyMic to my own needs. That is how DaCapyMic came to be.

This is not intended to compete with or diminish the original projects. Huge respect to the developers who made it possible.

## Features

- AI-powered noise suppression using DeepFilterNet
- Adjustable noise gate, compressor, limiter and output gain
- Configurable buffer size, sample rate and channel count
- Audio device selection and integrated microphone monitoring
- System tray operation and optional Windows startup
- Light, dark and system themes with custom accent colours
- Persistent settings and a selectable installation directory

## Installation

1. Download the Setup ZIP from the Releases section and extract it completely.
2. Double-click `Setup.cmd` (do not run it directly from the ZIP).
3. Choose an installation directory and follow the prompts. Internet access and Windows App Installer (winget) are required for the local build.

### What does the installer do?

- Defaults to `%LOCALAPPDATA%\Programs\DaCapyMic`, or an existing installation path. You can choose another writable directory.
- If no prebuilt EXE is included, it checks Python 3.15 through 3.12 in descending order, offers to install missing versions via winget, and checks binary package availability. It creates a virtual environment, downloads DeepFilterNet-VST and builds the EXE using PyInstaller.
- For updates, it stops DaCapyMic before replacing the EXE and backs up a different existing EXE. Your settings are retained.
- Optionally creates Start menu and desktop shortcuts.
- If VB-CABLE is missing, it offers to download it from the official website, verifies the digital signature and launches the driver installer with Windows UAC elevation. Select **Install Driver** if prompted and restart Windows afterwards.
- The graphical installer uses German when Windows display language is German and English otherwise. The application itself remains German. The installer follows the Windows light/dark theme and uses a pink accent and animated pink progress bar.
- Choose per-user or all-users installation (default paths: `%LOCALAPPDATA%\Programs\DaCapyMic` and `C:\Tools\DaCapyMic`). All-users setup requests administrator rights. Desktop and Start menu shortcuts are independently selectable.
- Startup shortcuts use the personal or common Startup folder according to installation scope. The filter starts automatically after installation and at sign-in when suitable devices are available; check device selection if it does not start. Personal settings remain per user.
- The installer retries locked file replacement and reports failures. Log: `%TEMP%\DaCapyMic-Setup.log`. It offers to open Windows Sound settings after installation.
- Python patch updates are checked via winget and pip is upgraded, including in the build environment.

If setup fails, note the error shown in the setup window. Uninstall DaCapyMic via Windows Settings. Python, VB-CABLE, build files and personal settings are retained.

### Important: Windows default audio devices

After installing VB-CABLE, Windows may automatically change the default playback or recording device. If you suddenly hear no sound, open **Settings > System > Sound** and select your usual speakers or headphones as the output device. Check the input device as well. Use `CABLE Input` as the output inside DaCapyMic and `CABLE Output` as the microphone in applications that should receive filtered audio. Do not select `CABLE Input` as your general Windows playback device.

### Configure your microphone

1. Select your physical microphone as the input device.
2. Select `CABLE Input (VB-Audio Virtual Cable)` as the output device.
3. If the filter has not started automatically, start it manually.
4. Select `CABLE Output` as the microphone in Discord, Teams, OBS or other applications.

## Live test and status colours

The microphone live test remains active when switching tabs, so filter adjustments can be heard while testing. Active is always green (including the tray icon), stopped is neutral grey, starting is yellow and errors are red, independently of the selected accent colour.

## Default settings

| Setting | Default |
|---|---|
| Buffer | 512 samples |
| Sample rate | 48,000 Hz |
| Channels | 2 |
| Noise gate | Enabled |
| Gate threshold | −35 dB |
| Gate ratio | 3:1 |
| Gate attack | 1 ms |
| Gate release | 150 ms |
| Compressor | Enabled |
| Compressor threshold | −18 dB |
| Compressor ratio | 3:1 |
| Limiter | Enabled |
| Limiter threshold | −2 dB |
| Output gain | 0 dB |
| Theme | System |
| Accent colour | Neutral |
| Autostart | Open window and start filter if configured |

These are starting values and can be adjusted to your needs.

## Credits & special thanks

A huge thank you to all the developers whose work made this project possible.

- **[CapyMic](https://github.com/jataemuso/CapyMic)** – the original project and foundation of DaCapyMic. Thank you, jataemuso!
- **[DeepFilterNet](https://github.com/Rikorose/DeepFilterNet)** – the AI-powered noise suppression engine.
- **[DeepFilterNet-VST](https://github.com/Rygtx/DeepFilterNet-VST)** – thank you to Rygtx for the VST integration.
- **[VB-Audio](https://vb-audio.com/Cable/)** – for the VB-CABLE virtual audio driver.
- **[Pedalboard](https://github.com/spotify/pedalboard)** – the audio processing library from Spotify.

Other projects used: [Python](https://www.python.org/), [PyInstaller](https://github.com/pyinstaller/pyinstaller), [Pillow](https://github.com/python-pillow/Pillow), [pystray](https://github.com/moses-palmer/pystray), [python-sounddevice](https://github.com/spatialaudio/python-sounddevice) and [NumPy](https://github.com/numpy/numpy).

**All credit goes to the original developers. Without their work, DaCapyMic would not exist.**

## Development status

Current version: **1.0**. The installer and clean Windows installation are still being tested. A modernised interface, standalone prebuilt installer, automated GitHub release builds and further audio improvements are planned.

## Feedback and issues

Feedback and bug reports are welcome through GitHub Issues. As this is a personal hobby project, regular updates and support cannot be guaranteed.

## Licensing and third-party components

The original copyrights and licence terms remain applicable. Licensing and redistribution requirements must be checked before public release; this acknowledgement does not replace required licence notices.

DaCapyMic is not an official product of CapyMic, DeepFilterNet, VB-Audio, Spotify or NVIDIA.

---

# Deutsche Version

**Dein Mikrofon. Deine Einstellungen. Deine Kontrolle.**

DaCapyMic ist ein privates Hobbyprojekt zur Echtzeit-Rauschunterdrückung und Mikrofonoptimierung unter Windows – insbesondere für Nutzer, die keine NVIDIA-Grafikkarte besitzen oder eine individuell konfigurierbare Alternative zu NVIDIA Broadcast suchen.

## Warum gibt es DaCapyMic?

Wer eine AMD- oder Intel-Grafikkarte nutzt, hat bei Lösungen wie NVIDIA Broadcast oft das Nachsehen: NVIDIA Broadcast setzt eine kompatible NVIDIA-RTX-Grafikkarte voraus. Als AMD-Nutzer fand ich das ziemlich frustrierend. Gute Mikrofon-Rauschunterdrückung sollte keine Frage der Grafikkartenmarke sein.

Eigentlich wollte ich nur eine unkomplizierte Rauschunterdrückung für mein Mikrofon. Allerdings hatte ich einige sehr spezielle Wünsche hinsichtlich der Bedienung, Audiofilter, Latenz, Darstellung und Windows-Integration. Deshalb habe ich das bestehende Projekt CapyMic an meine persönlichen Anforderungen angepasst und weiterentwickelt.

Aus dieser Idee entstand DaCapyMic. Dieses Hobbyprojekt verfolgt keine kommerziellen Ziele und soll keinesfalls die Arbeit der ursprünglichen Entwickler ersetzen oder herabsetzen.

## Funktionen

- KI-gestützte Echtzeit-Rauschunterdrückung mit DeepFilterNet
- Keine NVIDIA-Grafikkarte erforderlich
- Einstellbares Noise Gate, Kompressor und Limiter
- Anpassbare Ausgangsverstärkung, Puffergröße, Abtastrate und Kanalanzahl
- Integrierter Mikrofontest und Auswahl der Audiogeräte
- Betrieb im Windows-Infobereich und optionaler Autostart
- Helles und dunkles Design, automatische Systemanpassung und Akzentfarben
- Speicherung persönlicher Einstellungen und frei wählbarer Installationspfad

## Installation

1. Lade die aktuelle Setup-ZIP aus dem Releases-Bereich herunter.
2. Entpacke das Archiv und starte `Setup.cmd`.
3. Wähle den Installationspfad und folge den Anweisungen.

Der aktuelle Installer baut die Anwendung lokal und versucht, fehlende Abhängigkeiten automatisch einzurichten. Internetzugang und Windows App Installer (winget) werden benötigt. Für VB-CABLE sind Administratorrechte und gegebenenfalls ein Neustart erforderlich.

### Was macht der Installer?

- Standardpfad: `%LOCALAPPDATA%\Programs\DaCapyMic`; vorhandene Installationen werden berücksichtigt. Ein anderer beschreibbarer Ordner ist möglich.
- Ohne mitgelieferte EXE prüft das Setup Python 3.15 bis 3.12 (in dieser Reihenfolge), bietet fehlende Versionen über winget an und prüft verfügbare Binärpakete. Anschließend erstellt es eine virtuelle Python-Umgebung, lädt DeepFilterNet-VST und baut die EXE mit PyInstaller.
- Bei Updates beendet es DaCapyMic vor dem Austausch der EXE und sichert eine abweichende alte EXE. Einstellungen bleiben erhalten.
- Erstellt auf Wunsch Startmenü- und Desktop-Verknüpfungen.
- Fehlt VB-CABLE, bietet das Setup den Download von der Herstellerseite an, prüft die digitale Signatur und startet das Treibersetup mit Windows-UAC. Dort gegebenenfalls **Install Driver** wählen und Windows neu starten.
- Der grafische Installer verwendet bei deutscher Windows-Anzeigesprache Deutsch, sonst Englisch. Die Anwendung selbst bleibt deutschsprachig. Der Installer übernimmt das helle oder dunkle Windows-Design und verwendet Pink als Akzentfarbe sowie für den animierten Fortschrittsbalken.
- Installation nur für mich oder für alle Benutzer (Standardpfade: `%LOCALAPPDATA%\Programs\DaCapyMic` bzw. `C:\Tools\DaCapyMic`). Die globale Installation fordert Administratorrechte an. Desktop- und Startmenü-Verknüpfungen sind unabhängig auswählbar.
- Der Autostart nutzt je nach Installationsart den persönlichen oder globalen Autostartordner. Der Filter startet nach der Installation und bei der Anmeldung automatisch, sofern passende Geräte verfügbar sind. Andernfalls Geräteauswahl prüfen. Einstellungen bleiben benutzerspezifisch.
- Bei gesperrten Dateien wiederholt der Installer den Austausch und meldet Fehler. Protokoll: `%TEMP%\DaCapyMic-Setup.log`. Am Ende können die Windows-Soundeinstellungen geöffnet werden.
- Python-Patchupdates werden über winget geprüft und pip wird auch in der Build-Umgebung aktualisiert.

Bei Problemen die Fehlermeldung im Setup-Fenster notieren. Die Deinstallation erfolgt über Windows-Einstellungen; Python, VB-CABLE, Build-Dateien und persönliche Einstellungen bleiben erhalten.

### Wichtig: Windows-Standardaudiogeräte

Nach der Installation von VB-CABLE kann Windows das Standard-Wiedergabe- oder Aufnahmegerät automatisch ändern. Falls du plötzlich keinen Ton mehr hörst, öffne **Einstellungen > System > Sound** und wähle deine gewohnten Lautsprecher oder Kopfhörer als Ausgabegerät. Prüfe auch das Eingabegerät. Verwende `CABLE Input` als Ausgabe in DaCapyMic und `CABLE Output` als Mikrofon in Anwendungen, die gefiltertes Audio erhalten sollen. Wähle `CABLE Input` nicht als allgemeines Windows-Wiedergabegerät.

### Mikrofon einrichten

1. Wähle dein physisches Mikrofon als Eingabegerät.
2. Wähle `CABLE Input (VB-Audio Virtual Cable)` als Ausgabegerät.
3. Falls der Filter nicht automatisch gestartet ist, starte ihn manuell.
4. Wähle in Discord, Teams, OBS oder anderen Anwendungen `CABLE Output` als Mikrofon.

## Livetest und Statusfarben

Der Mikrofon-Livetest bleibt beim Reiterwechsel aktiv, sodass Filteränderungen während des Tests hörbar sind. Aktiv ist immer grün (auch im Tray), gestoppt neutralgrau, Startvorgänge gelb und Fehler rot – unabhängig von der gewählten Akzentfarbe.

## Standardeinstellungen

| Einstellung | Standardwert |
|---|---|
| Buffer | 512 Samples |
| Abtastrate | 48.000 Hz |
| Kanäle | 2 |
| Noise Gate | Aktiviert |
| Gate-Schwelle | −35 dB |
| Gate-Ratio | 3:1 |
| Gate-Attack | 1 ms |
| Gate-Release | 150 ms |
| Kompressor | Aktiviert |
| Kompressor-Schwelle | −18 dB |
| Kompressor-Ratio | 3:1 |
| Limiter | Aktiviert |
| Limiter-Schwelle | −2 dB |
| Ausgangsverstärkung | 0 dB |
| Design | System |
| Akzentfarbe | Neutral |
| Autostart | Fenster öffnen und Filter starten, falls eingerichtet |

Die Einstellungen dienen als Ausgangspunkt und können individuell angepasst werden.

## Credits & Special Thanks

Ein großes Dankeschön geht an alle Entwickler, deren Arbeit dieses Projekt überhaupt erst ermöglicht hat.

- **[CapyMic](https://github.com/jataemuso/CapyMic)** – das ursprüngliche Projekt und die Grundlage von DaCapyMic. Vielen Dank an jataemuso!
- **[DeepFilterNet](https://github.com/Rikorose/DeepFilterNet)** – die Grundlage der KI-gestützten Rauschunterdrückung.
- **[DeepFilterNet-VST](https://github.com/Rygtx/DeepFilterNet-VST)** – vielen Dank an Rygtx für die VST-Integration.
- **[VB-Audio](https://vb-audio.com/Cable/)** – für das virtuelle Audiokabel VB-CABLE.
- **[Pedalboard](https://github.com/spotify/pedalboard)** – die Audioverarbeitungsbibliothek von Spotify.

Weitere verwendete Projekte: [Python](https://www.python.org/), [PyInstaller](https://github.com/pyinstaller/pyinstaller), [Pillow](https://github.com/python-pillow/Pillow), [pystray](https://github.com/moses-palmer/pystray), [python-sounddevice](https://github.com/spatialaudio/python-sounddevice) und [NumPy](https://github.com/numpy/numpy).

**All credit goes to the original developers. Without their work, DaCapyMic would not exist.**

## Entwicklungsstatus

Aktuelle Version: **1.0**. Der Installer und die vollständige Neuinstallation auf einem frischen Windows-System befinden sich noch in der Testphase.

Geplant sind eine modernisierte Oberfläche, ein eigenständiger vorab kompilierter Windows-Installer, automatisierte GitHub-Release-Builds und weitere Audiooptimierungen.

## Feedback und Fehlerberichte

Fehler, Verbesserungsvorschläge und Ideen können gerne über GitHub-Issues gemeldet werden. Da es sich um ein privates Hobbyprojekt handelt, kann keine regelmäßige Weiterentwicklung oder ein garantierter Support zugesichert werden.

## Lizenz und Drittanbieter

DaCapyMic basiert auf bestehenden Projekten und verwendet Drittanbieter-Komponenten. Die jeweiligen Urheberrechte und Lizenzbedingungen bleiben bestehen. Die Lizenz- und Weiterverteilungsbedingungen sind vor einer öffentlichen Veröffentlichung noch zu prüfen; dieser Hinweis ersetzt keine erforderlichen Lizenztexte.

DaCapyMic ist kein offizielles Produkt von CapyMic, DeepFilterNet, VB-Audio, Spotify oder NVIDIA.

---

*Ein kleines Hobbyprojekt, entstanden aus sehr speziellen persönlichen Anforderungen – mit großem Respekt für die Arbeit der ursprünglichen Entwickler.*
# DaCapyMic
