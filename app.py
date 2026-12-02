"""Leverage Signal dashboard — single-file body (stable load)."""
from pathlib import Path
_body = Path(__file__).with_name("_app_body.txt")
_code = _body.read_text() if _body.exists() else "".join(
    Path(__file__).with_name(f"_app_src_{i}.txt").read_text() for i in range(11)
)
exec(compile(_code, str(Path(__file__).with_name("app_body.py")), "exec"), {"__name__": "__main__", "__file__": str(Path(__file__).resolve())})
