import os

os.environ.setdefault("DATASEAL_AUTOSTART", "0")  # don't build the real app (and its DB file) during tests
