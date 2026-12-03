"""Leverage Signal — EMA + Vol@Cross + PVT + OI/Price confluence."""
from pathlib import Path
_root = Path(__file__).resolve().parent
parts = sorted(_root.glob("_app_body_*.txt"), key=lambda p: p.name)
if not parts:
    raise RuntimeError("No _app_body_*.txt found")
_code = "".join(p.read_text() for p in parts)
exec(compile(_code, str(_root / "app_body.py"), "exec"), {"__name__": "__main__", "__file__": str(Path(__file__).resolve())})
