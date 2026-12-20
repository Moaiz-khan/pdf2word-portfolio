"""WSGI entry point for PythonAnywhere's free, non-Docker web hosting."""
import os
import sys
from pathlib import Path

project = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project))

# Embedded WSGI servers may expose uwsgi rather than Python as sys.executable.
interpreter = Path.home() / ".virtualenvs" / "pdf2word" / "bin" / "python"
if not interpreter.is_file():
    raise RuntimeError("Create the pdf2word virtualenv as described in docs/PYTHONANYWHERE.md")
os.environ["PDF2WORD_PYTHON"] = str(interpreter)
os.environ.setdefault("OMP_THREAD_LIMIT", "1")

from web import app as application
