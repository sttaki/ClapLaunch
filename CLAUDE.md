# Project: ClapLaunch
macOS menu bar app that detects two consecutive hand claps via the microphone and responds by opening Spotify (playing "2soma - Senorita") and launching Visual Studio Code. Built as a persistent menu bar utility with start/stop control and launch-at-login support.

## Tech Stack
- Python 3.11+
- `rumps` — macOS menu bar app framework (lightweight, pure Python)
- `sounddevice` — real-time audio input from Mac microphone
- `numpy` — amplitude/peak analysis for clap detection
- `py2app` — bundle into a standalone .app for launch-at-login
- macOS AppleScript via `subprocess` — Spotify playback and VS Code launch

## Commands
- `python main.py` — Run the menu bar app (development mode)
- `python test_clap.py` — Run unit tests for detection logic
- `python calibrate.py` — Interactive mic calibration tool (prints live amplitude)
- `pip install -r requirements.txt` — Install dependencies
- `python setup.py py2app` — Build standalone .app bundle into `/dist`
- `cp -r dist/ClapLaunch.app /Applications/` — Install the built app

## Architecture
- `/main.py` — Entry point: initializes `rumps` menu bar app, starts detector thread
- `/app.py` — `rumps.App` subclass: menu bar UI, status display, start/stop/quit controls
- `/detector.py` — Clap detection engine (amplitude threshold + double-tap timing window)
- `/actions.py` — Launch actions: open Spotify with track URI, open VS Code
- `/config.py` — All tunable constants (thresholds, timing windows, track URI)
- `/calibrate.py` — CLI tool to visualize mic input levels for threshold tuning
- `/test_clap.py` — Tests for detection logic with synthetic audio samples
- `/setup.py` — py2app build configuration
- `/assets/icon.png` — Menu bar icon (18x18 template image, black on transparent)

## Menu Bar App Behavior (app.py)
The `rumps.App` should display:
- Menu bar icon (use a small clap/hand emoji as fallback if no icon file exists)
- Title showing status: "👏 Listening" or "⏸ Paused"
- Menu items:
  - **Start/Stop Listening** — toggles the detector thread on/off
  - **Calibrate** — opens a `rumps.alert` showing current mic amplitude for 5 seconds
  - **Launch at Login** — toggles adding/removing the .app from Login Items via `osascript`
  - **Quit** — stops detector thread, exits app

The audio detection loop runs in a `threading.Thread(daemon=True)` managed by the app class. When a double-clap triggers, show a `rumps.notification` ("ClapLaunch", "Double clap detected!", "Opening Spotify and VS Code") before executing actions.

## Login Items Integration
Toggle launch-at-login via AppleScript:
```
osascript -e 'tell application "System Events" to make login item at end with properties {path:"/Applications/ClapLaunch.app", hidden:true}'
```
Remove with:
```
osascript -e 'tell application "System Events" to delete login item "ClapLaunch"'
```
Store the current state in `~/.clap_launch_prefs.json`.

## Clap Detection Logic (detector.py)
Uses amplitude spike model, NOT frequency analysis:
1. Monitor RMS amplitude of audio buffer in real-time via `sounddevice.InputStream` callback
2. A "clap" = amplitude exceeds `CLAP_THRESHOLD` after being below `SILENCE_THRESHOLD`
3. A "double clap" = two claps within `CLAP_WINDOW_MS` (default: 800ms) with min gap of `CLAP_GAP_MIN_MS` (default: 100ms)
4. After triggering, enter cooldown (`COOLDOWN_SEC`, default: 3s) to prevent re-triggers
5. Callback must ONLY set flags/timestamps — never do work inside the audio callback

## Config Constants (config.py)
- `CLAP_THRESHOLD` — Spike level to register a clap (calibrate per environment)
- `SILENCE_THRESHOLD` — Baseline noise floor
- `CLAP_WINDOW_MS` — Max time between two claps for double-clap (800ms)
- `CLAP_GAP_MIN_MS` — Min gap to avoid single-spike false positives (100ms)
- `COOLDOWN_SEC` — Ignore input after trigger (3s)
- `SAMPLE_RATE` — 44100
- `BLOCK_SIZE` — 1024
- `SPOTIFY_TRACK_URI` — `spotify:track:<track_id>` for 2soma - Senorita

## Launch Actions (actions.py)
Spotify: `osascript -e 'tell application "Spotify" to play track "spotify:track:TRACK_ID"'`
VS Code: `open -a "Visual Studio Code"`
ALWAYS use `subprocess.Popen` (non-blocking) — never block the detector thread.

## Critical Rules
- NEVER do work inside the `sounddevice` audio callback — only set flags, use a separate thread to poll and act
- NEVER hardcode thresholds in detector.py — always read from config.py
- ALL `rumps` UI updates (title changes, notifications) MUST happen via `rumps.Timer` or from the main thread — rumps is not thread-safe
- Handle mic permission denial gracefully: show a `rumps.alert` explaining how to grant permission in System Settings > Privacy & Security > Microphone
- The Spotify track ID for "2soma - Senorita" must be confirmed from Spotify — do NOT guess
- The py2app setup.py must include `sounddevice`, `numpy`, and `rumps` in `packages` and `portaudio` dylib in `resources`

## Gotchas
- `sounddevice` requires PortAudio: `brew install portaudio` before pip install
- `rumps` requires `pyobjc-framework-Cocoa` — include in requirements.txt
- macOS Sonoma+ requires Microphone permission for the app — after bundling with py2app, the .app itself needs the permission (not Terminal)
- py2app builds can miss native dylibs — test the built .app from /Applications, not just `python main.py`
- Menu bar icon must be an 18x18 "template" PNG (black + transparency) for proper dark/light mode support

## Verification Checklist
After every task:
1. Run `python -m py_compile main.py app.py detector.py actions.py config.py` — no syntax errors
2. Run `python test_clap.py` — all tests pass
3. Run `python main.py` — confirm menu bar icon appears with correct menu items
4. Test double clap — confirm notification + both apps launch
