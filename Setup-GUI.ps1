$script:GermanUI = (Get-UICulture).TwoLetterISOLanguageName -eq 'de'
function L($de,$en) { if($script:GermanUI){$de}else{$en} }
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
$f=New-Object Windows.Forms.Form
$f.Text='DaCapyMic 1.0 Setup'; $f.ClientSize=New-Object Drawing.Size(680,430); $f.StartPosition='CenterScreen'; $f.FormBorderStyle='FixedDialog'; $f.MaximizeBox=$false; $f.BackColor=[Drawing.Color]::FromArgb(245,246,248); $f.Font=New-Object Drawing.Font('Segoe UI',10)
function Control($type,$text,$x,$y,$w,$h) { $c=New-Object "Windows.Forms.$type"; $c.Text=$text; $c.SetBounds($x,$y,$w,$h); $f.Controls.Add($c); $c }
$l=Control Label 'DaCapyMic' 24 16 620 38
$l.Font=New-Object Drawing.Font('Segoe UI',23,[Drawing.FontStyle]::Bold)
$sub=Control Label (L 'Audio-Optimierung  |  Installationsassistent 1.0' 'Audio enhancement  |  Setup wizard 1.0') 26 57 620 25
$sub.ForeColor=[Drawing.Color]::DimGray
$u=Control RadioButton (L 'Nur fuer mich (empfohlen)' 'Just for me (recommended)') 26 100 620 28
$g=Control RadioButton (L 'Fuer alle Benutzer (Administratorrechte)' 'All users (administrator rights)') 26 132 620 28
$p=Control TextBox '' 26 176 490 28
$b=Control Button (L 'Durchsuchen...' 'Browse...') 526 174 128 32
$d=Control CheckBox (L 'Desktop-Verknuepfung erstellen' 'Create desktop shortcut') 26 220 620 28
$m=Control CheckBox (L 'Startmenue-Verknuepfung erstellen' 'Create Start menu shortcut') 26 252 620 28
$i=Control Button (L 'Installieren' 'Install') 524 378 130 36
$c=Control Button (L 'Abbrechen' 'Cancel') 382 378 130 36
$note=Control Label (L 'Fehlende Komponenten werden nach Zustimmung eingerichtet.' 'Missing components will be installed after approval.') 26 292 620 48
$bar=Control Panel '' 26 346 628 12
$bar.Visible=$false
$barFill=New-Object Windows.Forms.Panel
$barFill.SetBounds(0,0,150,12)
$bar.Controls.Add($barFill)
$script:barPosition=-150
$barTimer=New-Object Windows.Forms.Timer
$barTimer.Interval=25
$barTimer.Add_Tick({
 if($bar.Visible){
  $script:barPosition+=8
  if($script:barPosition -ge $bar.ClientSize.Width){$script:barPosition=-$barFill.Width}
  $barFill.Left=$script:barPosition
 }
})
$bar.Add_VisibleChanged({if($bar.Visible){$script:barPosition=-$barFill.Width; $barFill.Left=$script:barPosition; $barTimer.Start()}else{$barTimer.Stop()}})
$f.Add_FormClosed({$barTimer.Stop(); $barTimer.Dispose()})
$i.BackColor=[Drawing.Color]::FromArgb(55,65,81); $i.ForeColor=[Drawing.Color]::White; $i.FlatStyle='Flat'
# Follow Windows app theme, not the taskbar theme.
$theme=Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize' -ErrorAction SilentlyContinue
$dark=($null -ne $theme.AppsUseLightTheme -and $theme.AppsUseLightTheme -eq 0)
if($dark){
 $f.BackColor=[Drawing.Color]::FromArgb(32,32,32); $fg=[Drawing.Color]::FromArgb(240,240,240); $surface=[Drawing.Color]::FromArgb(48,48,48); $muted=[Drawing.Color]::FromArgb(190,190,190)
}else{
 $f.BackColor=[Drawing.Color]::FromArgb(243,243,243); $fg=[Drawing.Color]::FromArgb(25,25,25); $surface=[Drawing.Color]::White; $muted=[Drawing.Color]::FromArgb(85,85,85)
}
$f.ForeColor=$fg
foreach($ctl in $f.Controls){
 $ctl.ForeColor=$fg
 if($ctl -is [Windows.Forms.Button]){$ctl.UseVisualStyleBackColor=$false; $ctl.FlatStyle='Flat'; $ctl.BackColor=$surface; $ctl.FlatAppearance.BorderColor=$muted}
 elseif($ctl -is [Windows.Forms.TextBox]){$ctl.BackColor=$surface}
 elseif($ctl -is [Windows.Forms.RadioButton] -or $ctl -is [Windows.Forms.CheckBox]){$ctl.UseVisualStyleBackColor=$false; $ctl.BackColor=$f.BackColor}
}
$sub.ForeColor=$muted; $note.ForeColor=$muted
$accent=if($dark){[Drawing.Color]::FromArgb(244,114,182)}else{[Drawing.Color]::FromArgb(190,24,93)}
$bar.BackColor=if($dark){[Drawing.Color]::FromArgb(65,65,65)}else{[Drawing.Color]::FromArgb(220,220,220)}
$barFill.BackColor=$accent
$i.BackColor=$accent
$i.ForeColor=if($dark){[Drawing.Color]::Black}else{[Drawing.Color]::White}
$i.FlatAppearance.BorderColor=$accent
$l.ForeColor=$accent
$i.FlatAppearance.MouseOverBackColor=if($dark){[Drawing.Color]::FromArgb(249,168,212)}else{[Drawing.Color]::FromArgb(157,23,77)}
if($dark){
 try {
 Add-Type -TypeDefinition 'using System; using System.Runtime.InteropServices; public static class DaCapyMicDwm { [DllImport("dwmapi.dll")] public static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int s); }'
 $f.Add_Shown({try{$v=1; $r=[DaCapyMicDwm]::DwmSetWindowAttribute($f.Handle,20,[ref]$v,4); if($r -ne 0){[void][DaCapyMicDwm]::DwmSetWindowAttribute($f.Handle,19,[ref]$v,4)}}catch{}})
 }catch{}
}
$script:busy=$false
$f.Add_FormClosing({param($sender,$e) if($script:busy){$e.Cancel=$true}})
function DefaultPath($globalScope) { $h=if($globalScope){'HKLM:'}else{'HKCU:'}; $old=Get-ItemProperty "${h}\Software\Microsoft\Windows\CurrentVersion\Uninstall\DaCapyMic" -ErrorAction SilentlyContinue; if($old.InstallLocation){$old.InstallLocation}elseif($globalScope){'C:\Tools\DaCapyMic'}else{Join-Path $env:LOCALAPPDATA 'Programs\DaCapyMic'} }
$u.Add_CheckedChanged({if($u.Checked){$p.Text=DefaultPath $false}}); $g.Add_CheckedChanged({if($g.Checked){$p.Text=DefaultPath $true}})
$u.Checked=$true; $d.Checked=$true; $m.Checked=$true
$b.Add_Click({$dlg=New-Object Windows.Forms.FolderBrowserDialog; $dlg.SelectedPath=$p.Text; if($dlg.ShowDialog() -eq 'OK'){$p.Text=$dlg.SelectedPath}; $dlg.Dispose()})
$c.Add_Click({$f.Close()})
$i.Add_Click({try {
 $target=[IO.Path]::GetFullPath([Environment]::ExpandEnvironmentVariables($p.Text.Trim())); if($target -match '["\r\n]' -or $target -eq [IO.Path]::GetPathRoot($target)){throw (L 'Bitte einen gueltigen Programmordner waehlen.' 'Please choose a valid installation folder.')}
 $args='-NoProfile -STA -ExecutionPolicy Bypass -File "'+(Join-Path $PSScriptRoot 'Install.ps1')+'" -dest "'+$target.TrimEnd('\')+'"'; if($g.Checked){$args+=' -GlobalInstall'}; if($d.Checked){$args+=' -Desktop'}; if($m.Checked){$args+=' -Menu'}
 $status=Join-Path $env:TEMP ('DaCapyMic-status-'+[guid]::NewGuid().ToString()+'.txt'); [IO.File]::WriteAllText($status,(L 'Installation startet ...' 'Starting installation ...')); $args+=' -StatusFile "'+$status+'"'
 $script:busy=$true; foreach($control in @($i,$c,$u,$g,$p,$b,$d,$m)){$control.Enabled=$false}; $bar.Visible=$true
 if($g.Checked){$proc=Start-Process powershell.exe -ArgumentList $args -Verb RunAs -WindowStyle Hidden -PassThru}else{$proc=Start-Process powershell.exe -ArgumentList $args -WindowStyle Hidden -PassThru}
 while(!$proc.HasExited){try{$note.Text=[IO.File]::ReadAllText($status)}catch{}; [Windows.Forms.Application]::DoEvents(); Start-Sleep -Milliseconds 200; $proc.Refresh()}
 $script:busy=$false; $bar.Visible=$false; Remove-Item -LiteralPath $status -ErrorAction SilentlyContinue; if($proc.ExitCode -eq 2){[Windows.Forms.MessageBox]::Show((L 'DaCapyMic installiert. VB-CABLE fehlt noch oder benoetigt einen Neustart.' 'DaCapyMic installed. VB-CABLE is missing or requires a restart.'),'DaCapyMic')|Out-Null; $f.Close(); return}; if($proc.ExitCode -ne 0){$detail=(L 'Unbekannter Installationsfehler.' 'Unknown installation error.'); if(Test-Path ($status+'.error')){$detail=[IO.File]::ReadAllText($status+'.error'); Remove-Item ($status+'.error') -ErrorAction SilentlyContinue}; throw (L "$detail`n`nProtokoll: $env:TEMP\DaCapyMic-Setup.log" "$detail`n`nLog: $env:TEMP\DaCapyMic-Setup.log")}; if([Windows.Forms.MessageBox]::Show((L 'Installation abgeschlossen. Windows-Audioausgabe jetzt kontrollieren?' 'Installation complete. Check Windows audio output now?'),'DaCapyMic','YesNo','Question') -eq 'Yes'){Start-Process 'ms-settings:sound'}; Start-Process -FilePath (Join-Path $target 'DaCapyMic.exe') -ArgumentList '--after-install'; $f.Close()
 }catch{[Windows.Forms.MessageBox]::Show($_.Exception.Message,'DaCapyMic Setup')|Out-Null; $script:busy=$false; $bar.Visible=$false; foreach($control in @($i,$c,$u,$g,$p,$b,$d,$m)){$control.Enabled=$true}}})
[void]$f.ShowDialog()
