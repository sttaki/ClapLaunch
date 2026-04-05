"""Interactive CLI tool to visualize mic input levels for threshold tuning."""

import os
import sys
import time
import numpy as np
import sounddevice as sd
from config import SAMPLE_RATE, BLOCK_SIZE, CLAP_THRESHOLD, SILENCE_THRESHOLD

LOG_PATH = os.path.join(os.path.dirname(__file__), "calibration_log.txt")


def main():
    print("ClapLaunch Calibration Tool")
    print("=" * 40)
    print(f"Sample rate:       {SAMPLE_RATE} Hz")
    print(f"Block size:        {BLOCK_SIZE}")
    print(f"Clap threshold:    {CLAP_THRESHOLD}")
    print(f"Silence threshold: {SILENCE_THRESHOLD}")
    print("=" * 40)
    print("Clap near the mic to see amplitude spikes.")
    print(f"Logging to: {LOG_PATH}")
    print("Will record for 10 seconds. Clap a few times!\n")

    log_file = open(LOG_PATH, "w")
    log_file.write("timestamp,rms,is_clap\n")
    start_time = time.time()

    def callback(indata, frames, time_info, status):
        rms = float(np.sqrt(np.mean(indata ** 2)))
        elapsed = time.time() - start_time
        is_clap = rms >= CLAP_THRESHOLD
        log_file.write(f"{elapsed:.3f},{rms:.6f},{is_clap}\n")
        bar_len = int(min(rms * 100, 50))
        bar = "#" * bar_len
        marker = " CLAP!" if is_clap else ""
        sys.stdout.write(f"\rRMS: {rms:.4f} |{bar:<50}|{marker}   ")
        sys.stdout.flush()

    try:
        with sd.InputStream(
            samplerate=SAMPLE_RATE,
            blocksize=BLOCK_SIZE,
            channels=1,
            callback=callback,
        ):
            print("Listening...")
            # Record for 10 seconds
            sd.sleep(10000)
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f"\nError: {e}")
        print(
            "Make sure microphone access is granted in "
            "System Settings > Privacy & Security > Microphone"
        )
        sys.exit(1)
    finally:
        log_file.close()

    print(f"\n\nDone! Log saved to {LOG_PATH}")


if __name__ == "__main__":
    main()
