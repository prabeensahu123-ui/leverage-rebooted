"""Leverage Signal loader — executes body if present and large enough."""
import os, sys

BODY = "_app_body.txt"
MIN_SIZE = 10000

if os.path.exists(BODY) and os.path.getsize(BODY) > MIN_SIZE:
    with open(BODY, encoding="utf-8") as f:
        code = f.read()
    exec(compile(code, BODY, "exec"), {"__name__": "__main__", "__file__": os.path.abspath(BODY)})
else:
    import streamlit as st
    st.error("App body missing or incomplete. Check _app_body.txt")
    st.stop()
