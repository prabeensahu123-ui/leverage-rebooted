"""Leverage Signal loader"""
from pathlib import Path
_root = Path(__file__).resolve().parent
body = _root / "_app_body.txt"
if body.exists() and body.stat().st_size > 5000:
    _code = body.read_text()
else:
    parts = sorted(_root.glob("_app_body_*.txt"), key=lambda p: p.name)
    _code = "".join(p.read_text() for p in parts) if parts else ""
if len(_code) < 5000:
    raise RuntimeError("Body source incomplete")
exec(compile(_code, str(_root / "app_body.py"), "exec"), {"__name__": "__main__", "__file__": str(Path(__file__).resolve())})
