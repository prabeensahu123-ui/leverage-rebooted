"""Leverage Signal — single body loader (EMA + Vol + PVT + OI)."""
from pathlib import Path
_root = Path(__file__).resolve().parent
body = _root / "_app_body.txt"
if body.exists() and body.stat().st_size > 1000:
    _code = body.read_text()
else:
    parts = sorted(_root.glob("_app_body_*.txt"), key=lambda p: p.name)
    if parts:
        _code = "".join(p.read_text() for p in parts)
    else:
        raise RuntimeError("No body source found")
exec(compile(_code, str(_root / "app_body.py"), "exec"), {"__name__": "__main__", "__file__": str(Path(__file__).resolve())})
