# ClapLaunch Configuration Constants

# Audio input settings
SAMPLE_RATE = 44100
BLOCK_SIZE = 1024

# Clap detection thresholds (tune via calibrate.py)
CLAP_THRESHOLD = 0.03       # RMS amplitude spike to register a clap
SILENCE_THRESHOLD = 0.005   # Baseline noise floor

# Double-clap timing (milliseconds)
CLAP_WINDOW_MS = 800        # Max time between two claps
CLAP_GAP_MIN_MS = 100       # Min gap to avoid single-spike false positives

# Cooldown after trigger
COOLDOWN_SEC = 3

# Spotify track URI — "Señorita" by 2soma (confirmed)
SPOTIFY_TRACK_URI = "spotify:track:7G4Zg7KDz2MJf33lEctpKo"

# VS Code project to open on trigger (set to your project path)
VSCODE_PROJECT_PATH = ""
