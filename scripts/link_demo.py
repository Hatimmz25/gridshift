"""Add a deployed Streamlit URL to the README."""
from pathlib import Path
import re
import sys

url = sys.argv[1] if len(sys.argv) == 2 else ""
if not re.fullmatch(r"https://[a-z0-9][a-z0-9-]*[.]streamlit[.]app/?", url):
    sys.exit("Provide the HTTPS home URL of your deployed Streamlit app.")
path = Path(__file__).resolve().parents[1] / "README.md"
lines = path.read_text(encoding="utf8").splitlines()
index = lines.index("<!-- demo -->")
if lines[index+1].startswith("[![Open in Streamlit]"):
    lines.pop(index+1)
lines.insert(index+1, f"[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)]({url})")
path.write_text("\n".join(lines)+"\n", encoding="utf8")
