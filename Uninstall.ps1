param([switch]$GlobalInstall)
$script:GermanUI = (Get-UICulture).TwoLetterISOLanguageName -eq 'de'
function L($de,$en) { if($script:GermanUI){$de}else{$en} }
$ErrorActionPreference='Stop'
if ((Read-Host (L 'DaCapyMic deinstallieren? Einstellungen bleiben erhalten. [j/N]' 'Uninstall DaCapyMic? Settings are retained. [y/N]')) -ne (L 'j' 'y')) { exit }
Get-Process DaCapyMic -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 1
if ($GlobalInstall) { $folders=@('CommonPrograms','CommonDesktopDirectory','CommonStartup'); $hive='HKLM:' } else { $folders=@('Programs','DesktopDirectory','Startup'); $hive='HKCU:' }; foreach ($folder in $folders) { Remove-Item (Join-Path ([Environment]::GetFolderPath($folder)) 'DaCapyMic.lnk') -ErrorAction SilentlyContinue }
Remove-Item "${hive}\Software\Microsoft\Windows\CurrentVersion\Uninstall\DaCapyMic" -ErrorAction SilentlyContinue
foreach ($name in 'DaCapyMic.exe','DaCapyMic-Backup.exe','README.md') { Remove-Item (Join-Path $PSScriptRoot $name) -ErrorAction SilentlyContinue }
Write-Host (L 'DaCapyMic entfernt. VB-CABLE und Einstellungen bleiben erhalten.' 'DaCapyMic removed. VB-CABLE and settings are retained.')
