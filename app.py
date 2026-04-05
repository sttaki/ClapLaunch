import os
import sys
import json
import queue
import threading
import subprocess
from detector import ClapDetector
from actions import run_actions

IS_MAC = sys.platform == "darwin"
IS_WIN = sys.platform == "win32"

PREFS_PATH = os.path.expanduser("~/.clap_launch_prefs.json")
ICON_PATH = os.path.join(os.path.dirname(__file__), "assets", "icon.png")


def _load_prefs():
    try:
        with open(PREFS_PATH, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _save_prefs(prefs):
    with open(PREFS_PATH, "w") as f:
        json.dump(prefs, f)


def _notify(title, subtitle, message):
    """Send a desktop notification cross-platform."""
    if IS_MAC:
        try:
            import rumps
            rumps.notification(title, subtitle, message)
            return
        except ImportError:
            pass
        # Fallback: osascript
        script = f'display notification "{message}" with title "{title}" subtitle "{subtitle}"'
        subprocess.Popen(["osascript", "-e", script])
    elif IS_WIN:
        try:
            from plyer import notification as plyer_notify
            plyer_notify.notify(title=title, message=f"{subtitle}\n{message}", timeout=5)
        except ImportError:
            pass
    else:
        try:
            subprocess.Popen(["notify-send", title, f"{subtitle}\n{message}"])
        except FileNotFoundError:
            pass


# ---------------------------------------------------------------------------
# macOS: use rumps for native menu bar experience
# ---------------------------------------------------------------------------
def _run_mac():
    import rumps

    class ClapLaunchApp(rumps.App):
        def __init__(self):
            icon = ICON_PATH if os.path.exists(ICON_PATH) else None
            super().__init__(
                name="ClapLaunch",
                title="\U0001f44f Listening",
                icon=icon,
                quit_button=None,
            )

            self._event_queue = queue.Queue()
            self._detector = ClapDetector(on_double_clap=self._enqueue_trigger)
            self._listening = False

            prefs = _load_prefs()
            self._launch_at_login = prefs.get("launch_at_login", False)

            self._toggle_item = rumps.MenuItem("Start Listening", callback=self._toggle)
            self._calibrate_item = rumps.MenuItem("Calibrate", callback=self._calibrate)
            self._login_item = rumps.MenuItem(
                "Launch at Login", callback=self._toggle_login,
            )
            self._login_item.state = self._launch_at_login
            self._quit_item = rumps.MenuItem("Quit", callback=self._quit)

            self.menu = [
                self._toggle_item,
                self._calibrate_item,
                self._login_item,
                None,
                self._quit_item,
            ]
            self._start_listening()

        def _enqueue_trigger(self):
            self._event_queue.put("triggered")

        @rumps.timer(0.25)
        def _poll_events(self, _):
            while not self._event_queue.empty():
                event = self._event_queue.get_nowait()
                if event == "triggered":
                    _notify("ClapLaunch", "Double clap detected!",
                            "Opening Spotify and VS Code")
                    run_actions()

        def _start_listening(self):
            try:
                self._detector.start()
                self._listening = True
                self.title = "\U0001f44f Listening"
                self._toggle_item.title = "Stop Listening"
            except Exception as e:
                self._listening = False
                rumps.alert(
                    title="Microphone Access Required",
                    message=(
                        f"ClapLaunch could not access the microphone:\n\n{e}\n\n"
                        "Please grant Microphone permission in:\n"
                        "System Settings > Privacy & Security > Microphone"
                    ),
                )

        def _stop_listening(self):
            self._detector.stop()
            self._listening = False
            self.title = "\u23f8 Paused"
            self._toggle_item.title = "Start Listening"

        def _toggle(self, _):
            if self._listening:
                self._stop_listening()
            else:
                self._start_listening()

        def _calibrate(self, _):
            if not self._listening:
                rumps.alert(title="Calibrate",
                            message="Start listening first to see mic levels.")
                return
            rms = self._detector.current_rms
            rumps.alert(
                title="Calibrate \u2014 Current Mic Level",
                message=(
                    f"Current RMS amplitude: {rms:.4f}\n\n"
                    "Clap near the mic and re-open this to see the spike.\n"
                    "Use calibrate.py for continuous live monitoring."
                ),
            )

        def _toggle_login(self, _):
            self._launch_at_login = not self._launch_at_login
            self._login_item.state = self._launch_at_login
            if self._launch_at_login:
                subprocess.Popen([
                    "osascript", "-e",
                    'tell application "System Events" to make login item at end '
                    'with properties {path:"/Applications/ClapLaunch.app", hidden:true}',
                ])
            else:
                subprocess.Popen([
                    "osascript", "-e",
                    'tell application "System Events" to delete login item "ClapLaunch"',
                ])
            _save_prefs({"launch_at_login": self._launch_at_login})

        def _quit(self, _):
            self._detector.stop()
            rumps.quit_application()

    ClapLaunchApp().run()


# ---------------------------------------------------------------------------
# Windows / Linux: use pystray for system tray
# ---------------------------------------------------------------------------
def _run_tray():
    import pystray
    from PIL import Image

    event_queue = queue.Queue()
    detector = ClapDetector(on_double_clap=lambda: event_queue.put("triggered"))
    listening = True

    # Create tray icon image
    if os.path.exists(ICON_PATH):
        icon_image = Image.open(ICON_PATH)
    else:
        # Generate a simple fallback icon
        icon_image = Image.new("RGB", (64, 64), color=(50, 50, 50))

    def _poll_events(icon):
        """Background thread that polls for double-clap events."""
        while icon.visible:
            try:
                event = event_queue.get(timeout=0.25)
                if event == "triggered":
                    _notify("ClapLaunch", "Double clap detected!",
                            "Opening Spotify and VS Code")
                    run_actions()
            except queue.Empty:
                pass

    def toggle_listening(icon, item):
        nonlocal listening
        if listening:
            detector.stop()
            listening = False
            icon.title = "ClapLaunch (Paused)"
        else:
            try:
                detector.start()
                listening = True
                icon.title = "ClapLaunch (Listening)"
            except Exception as e:
                _show_mic_error(e)
        icon.update_menu()

    def toggle_login(icon, item):
        prefs = _load_prefs()
        current = prefs.get("launch_at_login", False)
        new_state = not current

        if IS_WIN:
            _set_windows_startup(new_state)
        _save_prefs({"launch_at_login": new_state})
        icon.update_menu()

    def get_login_state():
        return _load_prefs().get("launch_at_login", False)

    def quit_app(icon, item):
        detector.stop()
        icon.stop()

    def get_toggle_text(item):
        return "Stop Listening" if listening else "Start Listening"

    menu = pystray.Menu(
        pystray.MenuItem(get_toggle_text, toggle_listening),
        pystray.MenuItem(
            "Launch at Login",
            toggle_login,
            checked=lambda item: get_login_state(),
        ),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit", quit_app),
    )

    icon = pystray.Icon("ClapLaunch", icon_image, "ClapLaunch (Listening)", menu)

    # Start detector
    try:
        detector.start()
    except Exception as e:
        _show_mic_error(e)

    # Start event poller in background
    poll_thread = threading.Thread(target=_poll_events, args=(icon,), daemon=True)
    poll_thread.start()

    icon.run()


def _show_mic_error(e):
    """Show microphone error message."""
    msg = f"ClapLaunch could not access the microphone:\n{e}\n"
    if IS_WIN:
        msg += "Check Settings > Privacy > Microphone"
    elif IS_MAC:
        msg += "Check System Settings > Privacy & Security > Microphone"
    else:
        msg += "Ensure your microphone is connected and accessible."
    print(msg)


def _set_windows_startup(enable):
    """Add or remove ClapLaunch from Windows startup."""
    if not IS_WIN:
        return
    import winreg
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
        if enable:
            exe_path = sys.executable if getattr(sys, 'frozen', False) else f'pythonw "{os.path.abspath("main.py")}"'
            winreg.SetValueEx(key, "ClapLaunch", 0, winreg.REG_SZ, exe_path)
        else:
            try:
                winreg.DeleteValue(key, "ClapLaunch")
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
    except OSError:
        pass


def run_app():
    """Launch the appropriate UI for the current platform."""
    if IS_MAC:
        _run_mac()
    else:
        _run_tray()
