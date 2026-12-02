"""Leverage Signal dashboard — b64 body chunks (stable, no split corruption)."""
from pathlib import Path
import base64
_root = Path(__file__).resolve().parent
_body = _root / "_app_body.txt"
if _body.exists():
    _code = _body.read_text()
else:
    b64s = sorted(_root.glob("_app_body_b64_*.txt"), key=lambda p: p.name)
    if b64s:
        _code = "".join(base64.b64decode(p.read_text().strip().encode("ascii")).decode("utf-8") for p in b64s)
    else:
        chunks = sorted(_root.glob("_app_body_*.txt"), key=lambda p: p.name)
        if chunks:
            _code = "".join(p.read_text() for p in chunks)
        else:
            _code = "".join((_root / f"_app_src_{i}.txt").read_text() for i in range(11))
exec(compile(_code, str(_root / "app_body.py"), "exec"), {"__name__": "__main__", "__file__": str(Path(__file__).resolve())})
