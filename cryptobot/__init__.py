import sys

# ccxt reads the exchange's answers with orjson when it is installed. Its newest release (3.13.0 on 25 Dec 2026) has four published
# flaws and no fix: a crafted answer can swap one key for another, and writing JSON can overrun a buffer (PYSEC-2026-4403 to 4406).
# Marked as missing here, ccxt falls back to Python's own json.
sys.modules["orjson"] = None
