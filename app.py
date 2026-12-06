"""Leverage Signal loader — full restore (paper trading + EMA/Vol/PVT/OI)"""
from pathlib import Path
_root = Path(__file__).resolve().parent
parts = sorted(_root.glob("_app_body_*.txt"), key=lambda p: p.name)
if parts:
    _code = "".join(p.read_text() for p in parts)
else:
    body = _root / "_app_body.txt"
    _code = body.read_text() if body.exists() else ""
if len(_code) < 15000:
    raise RuntimeError("Body incomplete (need full paper trading + indicators)")
exec(compile(_code, str(_root / "app_body.py"), "exec"), {"__name__": "__main__", "__file__": str(Path(__file__).resolve())})
