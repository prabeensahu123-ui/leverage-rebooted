"""Leverage Signal — zlib-packed body (EMA cross + stable)."""
from pathlib import Path
import zlib, base64
_root = Path(__file__).resolve().parent
parts = sorted(_root.glob("_pack_*.txt"), key=lambda p: int(p.stem.split("_")[-1]))
if parts:
    _b = "".join(p.read_text().strip() for p in parts)
    _code = zlib.decompress(base64.b64decode(_b)).decode("utf-8")
else:
    _code = "".join((_root / f"_app_src_{i}.txt").read_text() for i in range(11))
exec(compile(_code, str(_root / "app_body.py"), "exec"), {"__name__": "__main__", "__file__": str(Path(__file__).resolve())})
