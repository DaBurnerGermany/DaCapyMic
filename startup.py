"""Manage the current user's Windows Startup shortcut."""
import os
import sys
import subprocess
from pathlib import Path


def shortcut_path():
    if sys.platform != 'win32':
        raise OSError('Autostart ist nur unter Windows verfügbar.')
    return Path(os.environ['APPDATA']) / 'Microsoft/Windows/Start Menu/Programs/Startup/DaCapyMic.lnk'


def common_enabled():
    if sys.platform != 'win32':
        return False
    return (Path(os.environ.get('ProgramData', r'C:\ProgramData')) / 'Microsoft/Windows/Start Menu/Programs/Startup/DaCapyMic.lnk').is_file()


def is_enabled():
    try:
        return common_enabled() or shortcut_path().is_file()
    except (OSError, KeyError):
        return False


def set_enabled(enabled):
    path = shortcut_path()
    if common_enabled():
        path.unlink(missing_ok=True)
        return
    if not enabled:
        path.unlink(missing_ok=True)
        return
    if not getattr(sys, 'frozen', False):
        raise OSError('Bitte die installierte DaCapyMic.exe verwenden.')
    target = Path(sys.executable).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, DACAPY_LINK=str(path), DACAPY_EXE=str(target))
    script = "$ErrorActionPreference='Stop'; $s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:DACAPY_LINK); $s.TargetPath=$env:DACAPY_EXE; $s.Arguments='--autostart'; $s.WorkingDirectory=[IO.Path]::GetDirectoryName($env:DACAPY_EXE); $s.Save()"
    result = subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script], env=env, capture_output=True, text=True, creationflags=0x08000000, timeout=20)
    if result.returncode or not path.is_file():
        raise OSError(result.stderr.strip() or 'Verknüpfung konnte nicht erstellt werden.')
