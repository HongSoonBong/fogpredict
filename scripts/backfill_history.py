#!/usr/bin/env python3
"""Convenience script for backfilling historical data."""

import subprocess
import sys

if __name__ == "__main__":
    subprocess.run([sys.executable, "-m", "fogpredict.main", "backfill", *sys.argv[1:]])
