"""Leverage Signal — zlib-packed body (EMA9/21 cross + tech score + confidence)."""
from pathlib import Path
import zlib, base64
_root = Path(__file__).resolve().parent
parts = sorted(_root.glob("_pack_*.txt"), key=lambda p: int(p.stem.split("_")[-1]))
if parts:
    _b = "".join(p.read_text().strip() for p in parts)
    _code = zlib.decompress(base64.b64decode(_b)).decode("utf-8")
else:
    srcs = sorted(_root.glob("_app_src_*.txt"), key=lambda p: int(p.stem.split("_")[-1]))
    _code = "".join(p.read_text() for p in srcs)
exec(compile(_code, str(_root / "app_body.py"), "exec"), {"__name__": "__main__", "__file__": str(Path(__file__).resolve())})
