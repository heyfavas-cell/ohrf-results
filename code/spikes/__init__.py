"""Lets the published code run as written: its imports name `spikes.<module>`, and here the modules sit in code/."""
from pathlib import Path

__path__ = [str(Path(__file__).resolve().parent.parent)]
