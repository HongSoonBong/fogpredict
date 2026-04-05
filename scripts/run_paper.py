#!/usr/bin/env python3
"""Convenience script for running in paper trading mode."""

import os
import subprocess
import sys

if __name__ == "__main__":
    os.environ.setdefault("KIS_IS_PAPER", "true")
    subprocess.run([sys.executable, "-m", "fogpredict.main", "run"])
