"""Build configuration for ClapLaunch.

macOS:   python3 setup.py py2app
Windows: pip install pyinstaller && pyinstaller --onefile --noconsole --name ClapLaunch main.py
"""

import os
import sys

if sys.platform == "darwin":
    from setuptools import setup

    OPTIONS = {
        "argv_emulation": False,
        **({"iconfile": "assets/icon.png"} if os.path.exists("assets/icon.png") else {}),
        "plist": {
            "CFBundleName": "ClapLaunch",
            "CFBundleDisplayName": "ClapLaunch",
            "CFBundleIdentifier": "com.claplaunch.app",
            "CFBundleVersion": "1.0.0",
            "CFBundleShortVersionString": "1.0",
            "LSUIElement": True,
            "NSMicrophoneUsageDescription": (
                "ClapLaunch needs microphone access to detect hand claps."
            ),
        },
        "packages": ["rumps", "sounddevice", "numpy", "_sounddevice_data"],
    }

    setup(
        app=["main.py"],
        name="ClapLaunch",
        options={"py2app": OPTIONS},
        setup_requires=["py2app"],
    )

else:
    print("On Windows, build with PyInstaller:")
    print("  pip install pyinstaller")
    print("  pyinstaller --onefile --noconsole --name ClapLaunch main.py")
