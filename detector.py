import time
import threading
import numpy as np
import sounddevice as sd
from config import (
    SAMPLE_RATE,
    BLOCK_SIZE,
    CLAP_THRESHOLD,
    SILENCE_THRESHOLD,
    CLAP_WINDOW_MS,
    CLAP_GAP_MIN_MS,
    COOLDOWN_SEC,
)


class ClapDetector:
    """Detects double hand claps from microphone input using RMS amplitude."""

    def __init__(self, on_double_clap=None):
        self._on_double_clap = on_double_clap
        self._running = False
        self._stream = None
        self._thread = None

        # State shared between callback and polling thread
        self._lock = threading.Lock()
        self._last_rms = 0.0
        self._clap_times = []
        self._was_below_silence = True
        self._cooldown_until = 0.0

    @property
    def is_running(self):
        return self._running

    @property
    def current_rms(self):
        with self._lock:
            return self._last_rms

    def _audio_callback(self, indata, frames, time_info, status):
        """sounddevice callback — only set flags, never do work here."""
        rms = float(np.sqrt(np.mean(indata ** 2)))
        now = time.time()

        with self._lock:
            self._last_rms = rms

            if now < self._cooldown_until:
                return

            if rms < SILENCE_THRESHOLD:
                self._was_below_silence = True
                return

            if rms >= CLAP_THRESHOLD and self._was_below_silence:
                self._clap_times.append(now)
                self._was_below_silence = False

    def _poll_loop(self):
        """Background thread that checks for double-clap pattern and fires callback."""
        while self._running:
            time.sleep(0.05)

            with self._lock:
                if len(self._clap_times) < 2:
                    # Expire stale single claps
                    if (self._clap_times
                            and (time.time() - self._clap_times[0]) * 1000 > CLAP_WINDOW_MS):
                        self._clap_times.clear()
                    continue

                t1 = self._clap_times[-2]
                t2 = self._clap_times[-1]
                gap_ms = (t2 - t1) * 1000

                if CLAP_GAP_MIN_MS <= gap_ms <= CLAP_WINDOW_MS:
                    self._clap_times.clear()
                    self._cooldown_until = time.time() + COOLDOWN_SEC
                    triggered = True
                else:
                    # Keep only the most recent clap
                    self._clap_times = [self._clap_times[-1]]
                    triggered = False

            if triggered and self._on_double_clap:
                self._on_double_clap()

    def start(self):
        """Start listening for claps."""
        if self._running:
            return

        self._running = True
        self._stream = sd.InputStream(
            samplerate=SAMPLE_RATE,
            blocksize=BLOCK_SIZE,
            channels=1,
            callback=self._audio_callback,
        )
        self._stream.start()

        self._thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._thread.start()

    def stop(self):
        """Stop listening for claps."""
        self._running = False
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        if self._thread is not None:
            self._thread.join(timeout=2)
            self._thread = None
        with self._lock:
            self._clap_times.clear()
            self._cooldown_until = 0.0
