import sys
import subprocess
import webbrowser
from config import SPOTIFY_TRACK_URI, VSCODE_PROJECT_PATH

IS_MAC = sys.platform == "darwin"
IS_WIN = sys.platform == "win32"


def open_spotify():
    """Open Spotify and play the configured track."""
    if IS_MAC:
        script = (
            'tell application "Spotify"\n'
            '    activate\n'
            '    delay 1\n'
            f'    play track "{SPOTIFY_TRACK_URI}"\n'
            'end tell'
        )
        subprocess.Popen(["osascript", "-e", script])
    else:
        # On Windows/Linux, open the Spotify URI directly
        # This opens the Spotify desktop app if installed, or Spotify Web
        webbrowser.open(SPOTIFY_TRACK_URI)


def open_vscode():
    """Launch Visual Studio Code, optionally with a project."""
    args = ["code"]
    if VSCODE_PROJECT_PATH:
        args.append(VSCODE_PROJECT_PATH)

    if IS_MAC:
        subprocess.Popen(["open", "-a", "Visual Studio Code"] +
                         ([VSCODE_PROJECT_PATH] if VSCODE_PROJECT_PATH else []))
    elif IS_WIN:
        subprocess.Popen(args, shell=True)
    else:
        subprocess.Popen(args)


def run_actions():
    """Execute all launch actions."""
    open_spotify()
    open_vscode()
