param([Parameter(Mandatory=$true)][string]$dest,[switch]$GlobalInstall,[switch]$Desktop,[switch]$Menu,[string]$StatusFile)
$script:GermanUI = (Get-UICulture).TwoLetterISOLanguageName -eq 'de'
function L($de,$en) { if($script:GermanUI){$de}else{$en} }
Add-Type -AssemblyName System.Windows.Forms
function Ask($message) { [System.Windows.Forms.MessageBox]::Show($message,'DaCapyMic Setup','YesNo','Question') -eq 'Yes' }
$ErrorActionPreference = 'Stop'
function Stage($message) { Write-Host $message; if ($StatusFile) { [IO.File]::WriteAllText($StatusFile,$message) } }
Stage (L 'Installation wird vorbereitet ...' 'Preparing installation ...')
Set-Location $PSScriptRoot
$log = Join-Path $env:TEMP 'DaCapyMic-Setup.log'
Start-Transcript -Path $log -Force | Out-Null
trap { if ($StatusFile) { try { [IO.File]::WriteAllText($StatusFile + '.error', $_.Exception.Message) } catch {} }; Write-Host ($_ | Out-String) -ForegroundColor Red; try { Stop-Transcript | Out-Null } catch {}; exit 1 }

$dest = [IO.Path]::GetFullPath($dest)
$hive = if ($GlobalInstall) { 'HKLM:' } else { 'HKCU:' }
$programs = if ($GlobalInstall) { 'CommonPrograms' } else { 'Programs' }
$desktopFolder = if ($GlobalInstall) { 'CommonDesktopDirectory' } else { 'DesktopDirectory' }
New-Item -ItemType Directory -Force $dest | Out-Null
$probe = Join-Path $dest ([IO.Path]::GetRandomFileName())
try { [IO.File]::WriteAllText($probe,''); Remove-Item -LiteralPath $probe } catch { throw (L 'Keine Schreibrechte. Bitte einen Benutzerordner waehlen.' 'No write permission. Please choose a user folder.') }
$exe = Join-Path $dest 'DaCapyMic.exe'
$work = Join-Path $env:LOCALAPPDATA 'DaCapyMic-InstallerBuild'
$payload = Join-Path $PSScriptRoot 'DaCapyMic.exe'
New-Item -ItemType Directory -Force $work | Out-Null
if (!(Test-Path $payload)) {
    Write-Host (L 'Keine fertige EXE im Paket. DaCapyMic wird lokal gebaut.' 'No prebuilt EXE in package. Building DaCapyMic locally.')
    if (!(Get-Command winget -ErrorAction SilentlyContinue)) { throw (L 'Windows App Installer (winget) fehlt. Bitte aus dem Microsoft Store installieren.' 'Windows App Installer (winget) is missing. Install it from the Microsoft Store.') }
    New-Item -ItemType Directory -Force $work | Out-Null
    $python = $null
    foreach ($ver in @('3.15','3.14','3.13','3.12')) {
        $tag = $ver.Replace('.','')
        $candidate = Join-Path $env:LOCALAPPDATA "Programs\Python\Python$tag\python.exe"
        if (!(Test-Path $candidate)) {
            Write-Host (L "Python $ver fehlt. Kompatible Version wird gesucht." "Python $ver is missing. Looking for a compatible version.")
            if (!(Ask (L "Python $ver fehlt. Herunterladen und installieren?" "Python $ver is missing. Download and install it?"))) { continue }
            & winget install --id "Python.Python.$ver" --exact --scope user --accept-package-agreements --accept-source-agreements
        }
        if (!(Test-Path $candidate)) { continue }
        Stage (L "Python $ver und pip werden aktualisiert ..." "Updating Python $ver and pip ...")
        & winget upgrade --id "Python.Python.$ver" --exact --scope user --accept-package-agreements --accept-source-agreements --disable-interactivity
        # winget returns a nonzero code when no update is available; verify Python directly.
        & $candidate -m pip install --upgrade pip
        if ($LASTEXITCODE -ne 0) { Write-Warning 'pip-Update fehlgeschlagen; pruefe vorhandene Version.' }
        Stage (L "Kompatibilitaet von Python $ver wird geprueft ..." "Checking Python $ver compatibility ...")
        & $candidate -m pip download --only-binary=:all: --dest "$work\wheelcheck" pedalboard pyinstaller sounddevice numpy pillow pystray
        if ($LASTEXITCODE -eq 0) { $python = $candidate; break }
    }
    if (!$python) { throw (L 'Keine kompatible Python-Version gefunden.' 'No compatible Python version found.') }
    Stage (L 'Python-Umgebung wird eingerichtet ...' 'Setting up Python environment ...')
    & $python -m venv --clear "$work\.venv"
    if ($LASTEXITCODE) { throw (L 'Python-Umgebung fehlgeschlagen.' 'Python environment setup failed.') }
    Copy-Item "$PSScriptRoot\*.py" $work -Force
    $plugin = Join-Path $work 'PluginDeepFilter'
    $expected = Join-Path $plugin 'DeepFilterNet-v2026.4.2.1-windows\VST3\DeepFilterNet.vst3\Contents\x86_64-win\DeepFilterNet.vst3'
    if (!(Test-Path $expected)) {
        New-Item -ItemType Directory -Force $plugin | Out-Null
        $archive = Join-Path $work 'deepfilter.zip'
        Stage (L 'DeepFilterNet wird heruntergeladen ...' 'Downloading DeepFilterNet ...')
        Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/Rygtx/DeepFilterNet-VST/releases/download/2026.4.2.1/DeepFilterNet-v2026.4.2.1-windows.zip' -OutFile $archive
        Expand-Archive $archive $plugin -Force
        if (!(Test-Path $expected)) { throw (L 'DeepFilterNet: unerwartete Archivstruktur.' 'DeepFilterNet: unexpected archive structure.') }
    }
    $p = "$work\.venv\Scripts\python.exe"
    Stage (L 'Audiobibliotheken werden installiert ...' 'Installing audio libraries ...')
    & $p -m pip install --upgrade pip
    if ($LASTEXITCODE -ne 0) { Write-Warning 'pip-Update in venv fehlgeschlagen.' }
    & $p -m pip install pedalboard pillow pystray pyinstaller sounddevice numpy
    if ($LASTEXITCODE) { throw (L 'Abhaengigkeiten fehlgeschlagen.' 'Dependency installation failed.') }
    Stage (L 'DaCapyMic wird erstellt (dies kann einige Minuten dauern) ...' 'Building DaCapyMic (this may take a few minutes) ...')
    Push-Location $work
    try { & $p -m PyInstaller --noconfirm --onefile --windowed --name DaCapyMic --add-data 'PluginDeepFilter;PluginDeepFilter' app.py; if ($LASTEXITCODE) { throw (L 'Build fehlgeschlagen.' 'Build failed.') } } finally { Pop-Location }
    $payload = "$work\dist\DaCapyMic.exe"
}
if (!(Test-Path $payload)) { throw (L 'EXE fehlt.' 'EXE missing.') }
Stage (L 'Programmdateien werden installiert ...' 'Installing program files ...')
$staged = Join-Path $dest ('DaCapyMic-' + [guid]::NewGuid().ToString() + '.tmp')
$backup = Join-Path $dest ('DaCapyMic-' + [guid]::NewGuid().ToString() + '.bak')
Copy-Item -LiteralPath $payload -Destination $staged
try {
    $success = $false
    for ($attempt=1; $attempt -le 8; $attempt++) {
        Stage (L "DaCapyMic wird beendet und aktualisiert ($attempt/8) ..." "Stopping and updating DaCapyMic ($attempt/8) ...")
        $running = @(Get-Process -Name DaCapyMic -ErrorAction SilentlyContinue)
        foreach ($process in $running) { try { [void]$process.CloseMainWindow() } catch {} }
        if ($running.Count) { Start-Sleep -Seconds 2 }
        foreach ($process in @(Get-Process -Name DaCapyMic -ErrorAction SilentlyContinue)) {
            try { Stop-Process -Id $process.Id -Force -ErrorAction Stop; [void]$process.WaitForExit(3000) } catch { Write-Warning $_.Exception.Message }
        }
        try {
            if (Test-Path -LiteralPath $exe) { [IO.File]::Replace($staged,$exe,$backup) }
            else { [IO.File]::Move($staged,$exe) }
            $success=$true; break
        } catch { Write-Warning $_.Exception.Message; Start-Sleep -Seconds 2 }
    }
    if (!$success) { throw (L 'DaCapyMic konnte nicht aktualisiert werden: Die Programmdatei ist weiterhin gesperrt oder nicht beschreibbar. Bitte DaCapyMic schliessen und erneut versuchen. Die vorhandene EXE wurde nicht absichtlich entfernt.' 'Could not update DaCapyMic: the program file is still locked or not writable. Close DaCapyMic and try again. The existing EXE was not intentionally removed.') }
} finally { Remove-Item -LiteralPath $staged -ErrorAction SilentlyContinue }
Copy-Item "$PSScriptRoot\Uninstall.ps1" $dest -Force
Copy-Item "$PSScriptRoot\README.md" $dest -Force
$shell = New-Object -ComObject WScript.Shell
function Shortcut($path,$arguments) { $s=$shell.CreateShortcut($path); $s.TargetPath=$exe; $s.Arguments=$arguments; $s.WorkingDirectory=$dest; $s.Save() }
if ($Menu) { Shortcut (Join-Path ([Environment]::GetFolderPath($programs)) 'DaCapyMic.lnk') '' }
if ($Desktop) { Shortcut (Join-Path ([Environment]::GetFolderPath($desktopFolder)) 'DaCapyMic.lnk') '' }
$startup = Join-Path ([Environment]::GetFolderPath('Startup')) 'DaCapyMic.lnk'
$commonStartup = Join-Path ([Environment]::GetFolderPath('CommonStartup')) 'DaCapyMic.lnk'
if ($GlobalInstall) {
    Shortcut $commonStartup '--autostart'
    Remove-Item -LiteralPath $startup -Force -ErrorAction SilentlyContinue
} elseif (!(Test-Path $commonStartup)) {
    Shortcut $startup '--autostart'
}
Write-Host (L 'Autostart kann in DaCapyMic unter System eingestellt werden.' 'Startup can be configured under System in DaCapyMic.')
$key="${hive}\Software\Microsoft\Windows\CurrentVersion\Uninstall\DaCapyMic"
New-Item $key -Force | Out-Null
New-ItemProperty $key DisplayName -Value 'DaCapyMic' -Force | Out-Null
New-ItemProperty $key InstallLocation -Value $dest -Force | Out-Null
New-ItemProperty $key DisplayVersion -Value '1.0' -Force | Out-Null
New-ItemProperty $key UninstallString -Value ('powershell.exe -NoProfile -ExecutionPolicy Bypass -File "'+$dest+'\Uninstall.ps1"'+$(if ($GlobalInstall) {' -GlobalInstall'} else {''})) -Force | Out-Null
function Test-Cable {
    $devices = Get-CimInstance Win32_SoundDevice -ErrorAction SilentlyContinue | Where-Object { $_.Name -match 'VB-Audio.*Cable|VB-CABLE' -and $_.ConfigManagerErrorCode -eq 0 }
    return [bool]$devices
}
$cableReady = Test-Cable
if (!$cableReady) {
    try {
        if (!(Ask (L 'VB-CABLE fehlt. Offiziellen Treiber herunterladen und installieren?' 'VB-CABLE is missing. Download and install the official driver?'))) { throw (L 'Treiberinstallation abgelehnt.' 'Driver installation declined.') }
        Stage (L 'VB-CABLE wird heruntergeladen ...' 'Downloading VB-CABLE ...')
        $page = Invoke-WebRequest -UseBasicParsing 'https://vb-audio.com/Cable/'
        $links = @($page.Links | ForEach-Object { $_.href } | Where-Object { $_ -match '(?i)VBCABLE_Driver_Pack[^/]*\.zip(?:\?.*)?$' })
        if (!$links.Count) { throw (L 'Offizieller VB-CABLE Download nicht gefunden.' 'Official VB-CABLE download not found.') }
        $url = [Uri]::new([Uri]'https://vb-audio.com/Cable/', [string]$links[0])
        if ($url.Scheme -ne 'https' -or $url.Host -notin @('vb-audio.com','download.vb-audio.com','www.vb-audio.com')) { throw (L "Unerwartete Downloadadresse: $url" "Unexpected download URL: $url") }
        $driverDir = Join-Path $work ('VBCABLE-' + [guid]::NewGuid().ToString())
        New-Item -ItemType Directory -Force $driverDir | Out-Null
        $zip = Join-Path $driverDir 'driver.zip'
        Write-Host "VB-CABLE Download: $url"
        Invoke-WebRequest -UseBasicParsing $url.AbsoluteUri -OutFile $zip
        Expand-Archive -LiteralPath $zip -DestinationPath $driverDir -Force
        $setup = Get-ChildItem $driverDir -Recurse -Filter 'VBCABLE_Setup_x64.exe' | Select-Object -First 1
        if (!$setup) { throw (L 'VB-CABLE x64 Setup fehlt.' 'VB-CABLE x64 setup missing.') }
        $signature = Get-AuthenticodeSignature $setup.FullName
        if ($signature.Status -ne 'Valid') { throw (L "Treibersignatur nicht gueltig: $($signature.Status)" "Invalid driver signature: $($signature.Status)") }
        Stage (L 'Bitte VB-CABLE Treiberinstallation abschliessen ...' 'Please complete VB-CABLE driver installation ...')
        $driverProcess = Start-Process -FilePath $setup.FullName -WorkingDirectory $setup.DirectoryName -Verb RunAs -Wait -PassThru
        Write-Host "VB-CABLE Setup ExitCode: $($driverProcess.ExitCode)"
        for ($attempt=0; $attempt -lt 15; $attempt++) {
            $cableReady = Test-Cable
            if ($cableReady) { break }
            Start-Sleep -Seconds 2
        }
        if (!$cableReady) { throw (L 'VB-CABLE noch nicht erkannt. Neustart oder erneute Treiberinstallation erforderlich.' 'VB-CABLE not detected yet. Restart or reinstall the driver.') }
        [Windows.Forms.MessageBox]::Show((L 'VB-CABLE erkannt. Ein Windows-Neustart wird empfohlen.' 'VB-CABLE detected. Restarting Windows is recommended.'),'DaCapyMic Setup') | Out-Null
    } catch {
        Write-Warning ($_ | Out-String)
        [Windows.Forms.MessageBox]::Show((L "DaCapyMic wurde installiert, aber VB-CABLE ist noch nicht bereit. $($_.Exception.Message)`n`nProtokoll: $log" "DaCapyMic was installed, but VB-CABLE is not ready. $($_.Exception.Message)`n`nLog: $log"),'DaCapyMic Setup') | Out-Null
        Stop-Transcript | Out-Null
        exit 2
    }
}
Stage (L 'Installation abgeschlossen.' 'Installation complete.')
Write-Host (L 'Installation abgeschlossen.' 'Installation complete.') -ForegroundColor Green
Stop-Transcript | Out-Null

exit 0
