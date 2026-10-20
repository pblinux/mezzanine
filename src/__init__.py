"""Mezzanine: coherent musical phrases from a minimal input signal."""

import os
import sys
from pathlib import Path

# On macOS, a non-Homebrew Python can't find libfluidsynth on its own; pyfluidsynth falls back to
# HOMEBREW_PREFIX, which isn't always set. pretty_midi looks for pyfluidsynth only once, when it is
# first imported, so this runs here, before any mezzanine module imports it.
if sys.platform == "darwin" and "HOMEBREW_PREFIX" not in os.environ:
    for prefix in ("/opt/homebrew", "/usr/local"):
        if Path(prefix, "lib", "libfluidsynth.dylib").exists():
            os.environ["HOMEBREW_PREFIX"] = prefix
            break
