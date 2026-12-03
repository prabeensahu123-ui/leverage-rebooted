"""Leverage Signal — single body (EMA cross + Volume confirmation + PVT)."""
from pathlib import Path
_root = Path(__file__).resolve().parent
body = _root / "_app_body.txt"
if body.exists():
    _code = body.read_text()
else:
    srcs = sorted(_root.glob("_app_src_*.txt"), key=lambda p: int(p.stem.split("_")[-1]))
    if srcs:
        _code = "".join(p.read_text() for p in srcs)
    else:
        import zlib, base64
        parts = sorted(_root.glob("_pack_*.txt"), key=lambda p: int(p.stem.split("_")[-1]))
        _b = "".join(p.read_text().strip() for p in parts)
        _code = zlib.decompress(base64.b64decode(_b)).decode("utf-8")
exec(compile(_code, str(_root / "app_body.py"), "exec"), {"__name__": "__main__", "__file__": str(Path(__file__).resolve())})
