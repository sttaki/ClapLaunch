"""Unit tests for ClapDetector using synthetic audio-like data."""

import time
import unittest
import threading
from unittest.mock import MagicMock
from detector import ClapDetector
from config import (
    CLAP_THRESHOLD,
    SILENCE_THRESHOLD,
    CLAP_WINDOW_MS,
    CLAP_GAP_MIN_MS,
    COOLDOWN_SEC,
)


class FakeTimeData:
    """Helper to simulate audio callback invocations with controlled RMS values."""

    def __init__(self, detector):
        self.detector = detector

    def send_rms(self, rms_value):
        """Simulate an audio block with a given RMS amplitude."""
        import numpy as np
        # Create a flat signal array whose RMS equals rms_value
        block = np.full((1024, 1), rms_value, dtype=np.float32)
        self.detector._audio_callback(block, 1024, None, None)


class TestClapDetection(unittest.TestCase):

    def setUp(self):
        self.callback = MagicMock()
        self.detector = ClapDetector(on_double_clap=self.callback)
        # Mark as running so the poll loop logic works, but we'll drive it manually
        self.detector._running = True
        self.fake = FakeTimeData(self.detector)

    def tearDown(self):
        self.detector._running = False

    def test_single_clap_does_not_trigger(self):
        """A single clap should not fire the callback."""
        self.fake.send_rms(SILENCE_THRESHOLD * 0.5)  # silence
        self.fake.send_rms(CLAP_THRESHOLD + 0.1)     # clap
        self.fake.send_rms(SILENCE_THRESHOLD * 0.5)   # silence again

        # Manually run one poll cycle
        self._run_poll_once()
        self.callback.assert_not_called()

    def test_double_clap_triggers(self):
        """Two claps within the timing window should trigger."""
        # First clap
        self.fake.send_rms(SILENCE_THRESHOLD * 0.5)
        self.fake.send_rms(CLAP_THRESHOLD + 0.1)

        # Brief silence between claps
        self.fake.send_rms(SILENCE_THRESHOLD * 0.5)

        # Small delay to satisfy minimum gap
        time.sleep(CLAP_GAP_MIN_MS / 1000 + 0.05)

        # Second clap
        self.fake.send_rms(CLAP_THRESHOLD + 0.1)

        self._run_poll_once()
        self.callback.assert_called_once()

    def test_claps_too_close_does_not_trigger(self):
        """Two claps closer than CLAP_GAP_MIN_MS should not trigger."""
        self.fake.send_rms(SILENCE_THRESHOLD * 0.5)
        self.fake.send_rms(CLAP_THRESHOLD + 0.1)
        self.fake.send_rms(SILENCE_THRESHOLD * 0.5)
        # No delay — immediately send second clap
        self.fake.send_rms(CLAP_THRESHOLD + 0.1)

        self._run_poll_once()
        self.callback.assert_not_called()

    def test_claps_too_far_apart_does_not_trigger(self):
        """Two claps separated by more than CLAP_WINDOW_MS should not trigger."""
        self.fake.send_rms(SILENCE_THRESHOLD * 0.5)
        self.fake.send_rms(CLAP_THRESHOLD + 0.1)
        self.fake.send_rms(SILENCE_THRESHOLD * 0.5)

        time.sleep(CLAP_WINDOW_MS / 1000 + 0.1)

        # Expire the first clap
        self._run_poll_once()

        self.fake.send_rms(CLAP_THRESHOLD + 0.1)
        self._run_poll_once()
        self.callback.assert_not_called()

    def test_cooldown_prevents_retrigger(self):
        """After triggering, subsequent claps within cooldown should be ignored."""
        # Trigger a double clap
        self.fake.send_rms(SILENCE_THRESHOLD * 0.5)
        self.fake.send_rms(CLAP_THRESHOLD + 0.1)
        self.fake.send_rms(SILENCE_THRESHOLD * 0.5)
        time.sleep(CLAP_GAP_MIN_MS / 1000 + 0.05)
        self.fake.send_rms(CLAP_THRESHOLD + 0.1)
        self._run_poll_once()
        self.assertEqual(self.callback.call_count, 1)

        # Try another double clap immediately (within cooldown)
        self.fake.send_rms(SILENCE_THRESHOLD * 0.5)
        self.fake.send_rms(CLAP_THRESHOLD + 0.1)
        self.fake.send_rms(SILENCE_THRESHOLD * 0.5)
        time.sleep(CLAP_GAP_MIN_MS / 1000 + 0.05)
        self.fake.send_rms(CLAP_THRESHOLD + 0.1)
        self._run_poll_once()
        # Should still be 1 — cooldown blocked the second trigger
        self.assertEqual(self.callback.call_count, 1)

    def test_below_threshold_does_not_register(self):
        """Amplitude below CLAP_THRESHOLD should not register as a clap."""
        self.fake.send_rms(SILENCE_THRESHOLD * 0.5)
        self.fake.send_rms(CLAP_THRESHOLD * 0.5)  # loud but below threshold
        self.fake.send_rms(SILENCE_THRESHOLD * 0.5)
        time.sleep(CLAP_GAP_MIN_MS / 1000 + 0.05)
        self.fake.send_rms(CLAP_THRESHOLD * 0.5)

        self._run_poll_once()
        self.callback.assert_not_called()

    def test_current_rms_property(self):
        """current_rms should reflect the last audio block's RMS."""
        self.fake.send_rms(0.42)
        self.assertAlmostEqual(self.detector.current_rms, 0.42, places=2)

    def _run_poll_once(self):
        """Execute one iteration of the poll loop logic inline."""
        with self.detector._lock:
            if len(self.detector._clap_times) < 2:
                if (self.detector._clap_times
                        and (time.time() - self.detector._clap_times[0]) * 1000 > CLAP_WINDOW_MS):
                    self.detector._clap_times.clear()
                return

            t1 = self.detector._clap_times[-2]
            t2 = self.detector._clap_times[-1]
            gap_ms = (t2 - t1) * 1000

            if CLAP_GAP_MIN_MS <= gap_ms <= CLAP_WINDOW_MS:
                self.detector._clap_times.clear()
                self.detector._cooldown_until = time.time() + COOLDOWN_SEC
                triggered = True
            else:
                self.detector._clap_times = [self.detector._clap_times[-1]]
                triggered = False

        if triggered and self.detector._on_double_clap:
            self.detector._on_double_clap()


if __name__ == "__main__":
    unittest.main()
