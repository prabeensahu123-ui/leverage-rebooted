"""Leverage Signal — EMA cross + Vol confirmation + PVT."""
from pathlib import Path
_root = Path(__file__).resolve().parent
parts = sorted(_root.glob("_app_body_*.txt"), key=lambda p: p.name)
if parts:
    _code = "".join(p.read_text() for p in parts)
else:
    body = _root / "_app_body.txt"
    if body.exists():
        _code = body.read_text()
    else:
        srcs = sorted(_root.glob("_app_src_*.txt"), key=lambda p: int(p.stem.split("_")[-1]))
        _code = "".join(p.read_text() for p in srcs) if srcs else ""
exec(compile(_code, str(_root / "app_body.py"), "exec"), {"__name__": "__main__", "__file__": str(Path(__file__).resolve())})
