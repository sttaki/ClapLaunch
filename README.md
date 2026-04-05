# ClapLaunch 👏

A menu bar / system tray app that detects two consecutive hand claps via your microphone and responds by opening Spotify (playing "Señorita" by 2soma) and launching Visual Studio Code.

Works on **macOS** and **Windows**.

---

## Prerequisites

- **Python 3.11+** — [Download here](https://www.python.org/downloads/)
- **Spotify** desktop app installed
- **Visual Studio Code** installed

---

## Setup

### macOS

1. **Install Homebrew** (if you don't have it):
   ```bash
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   eval "$(/opt/homebrew/bin/brew shellenv)"
   ```

2. **Install PortAudio** (required for microphone access):
   ```bash
   brew install portaudio
   ```

3. **Install Python dependencies**:
   ```bash
   cd ClapLaunch
   pip3 install -r requirements.txt
   ```

4. **Calibrate for your microphone** (important!):
   ```bash
   python3 calibrate.py
   ```
   Clap near your mic a few times during the 10-second recording. When it finishes, open `calibration_log.txt` and find the highest RMS values from your claps. Then edit `config.py`:
   ```python
   CLAP_THRESHOLD = 0.03   # Set this to ~50% of your clap's peak RMS
   SILENCE_THRESHOLD = 0.005
   ```

5. **Run the app**:
   ```bash
   python3 main.py
   ```
   You should see a 👏 icon in your menu bar.

6. **(Optional) Build as a standalone app**:
   ```bash
   python3 setup.py py2app
   cp -r dist/ClapLaunch.app /Applications/
   ```
   Then click the menu bar icon → "Launch at Login" to start it automatically.

7. **Microphone permission**: macOS will ask for mic access the first time. Click "Allow". If it doesn't work, go to **System Settings → Privacy & Security → Microphone** and make sure the app is enabled.

---

### Windows

1. **Install Python 3.11+** from [python.org](https://www.python.org/downloads/). During installation, **check "Add Python to PATH"**.

2. **Install Python dependencies**:
   ```bash
   cd ClapLaunch
   pip install -r requirements.txt
   ```

3. **Calibrate for your microphone** (important!):
   ```bash
   python calibrate.py
   ```
   Clap near your mic a few times during the 10-second recording. When it finishes, open `calibration_log.txt` and find the highest RMS values from your claps. Then edit `config.py`:
   ```python
   CLAP_THRESHOLD = 0.03   # Set this to ~50% of your clap's peak RMS
   SILENCE_THRESHOLD = 0.005
   ```

4. **Run the app**:
   ```bash
   python main.py
   ```
   You should see a ClapLaunch icon in your system tray (bottom-right).

5. **(Optional) Build as a standalone .exe**:
   ```bash
   pip install pyinstaller
   pyinstaller --onefile --noconsole --name ClapLaunch main.py
   ```
   The executable will be in the `dist/` folder.

6. **(Optional) Start on login**: Right-click the tray icon → "Launch at Login". Or manually: press `Win+R`, type `shell:startup`, and copy `ClapLaunch.exe` into that folder.

7. **Microphone permission**: Windows may ask for mic access. Click "Yes". If it doesn't work, go to **Settings → Privacy → Microphone** and make sure the app is allowed.

---

## Configuration

Edit `config.py` to customize:

| Setting | Default | Description |
|---------|---------|-------------|
| `CLAP_THRESHOLD` | `0.03` | How loud a clap needs to be (tune with calibrate.py) |
| `SILENCE_THRESHOLD` | `0.005` | Baseline noise floor |
| `CLAP_WINDOW_MS` | `800` | Max time (ms) between two claps |
| `CLAP_GAP_MIN_MS` | `100` | Min time (ms) between claps to avoid false positives |
| `COOLDOWN_SEC` | `3` | Seconds to wait after triggering before listening again |
| `SPOTIFY_TRACK_URI` | Señorita by 2soma | Spotify track to play — change to any `spotify:track:ID` |
| `VSCODE_PROJECT_PATH` | (empty) | Path to a project folder to open in VS Code |

---

## Troubleshooting

**App doesn't detect claps:**
- Run `python3 calibrate.py` (or `python calibrate.py` on Windows) and check the RMS values
- Lower `CLAP_THRESHOLD` in `config.py` if your claps don't reach it
- Make sure your mic is not muted

**"Microphone access denied" error:**
- macOS: System Settings → Privacy & Security → Microphone → enable for the app
- Windows: Settings → Privacy → Microphone → allow apps to access your mic

**Spotify asks for permission every time (macOS):**
- This should be a one-time prompt. If it persists, open Spotify manually first, then try clapping.

**`brew` / `pip` / `python` not found:**
- macOS: Run `eval "$(/opt/homebrew/bin/brew shellenv)"` first. Use `pip3` and `python3` instead of `pip` and `python`.
- Windows: Reinstall Python and check "Add Python to PATH" during setup.

---

## How It Works

1. The app listens to your microphone in real-time using `sounddevice`
2. It calculates the RMS (volume) of each audio block
3. When it detects a loud spike (a clap) followed by another within 800ms, it triggers
4. On trigger: sends a notification, opens Spotify with the configured track, and launches VS Code
