"""Leverage Signal — single body loader"""
from pathlib import Path
_root = Path(__file__).resolve().parent
body = _root / "_app_body.txt"
if not body.exists() or body.stat().st_size < 5000:
    raise RuntimeError("_app_body.txt missing or incomplete")
_code = body.read_text()
exec(compile(_code, str(_root / "app_body.py"), "exec"), {"__name__": "__main__", "__file__": str(Path(__file__).resolve())})
