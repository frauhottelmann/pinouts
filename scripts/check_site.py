#!/usr/bin/env python3
"""Sanity checks for the built site in _site/ (run after scripts/build_site.py)."""
import json, re, subprocess, sys, tempfile
from pathlib import Path

DOCS, OUT = Path("docs"), Path("_site")
errors = []

index = OUT / "index.html"
if not index.is_file():
    sys.exit("FAIL: _site/index.html was not generated")
text = index.read_text(encoding="utf-8")

# every pinout page in docs/ must be listed in the sidebar and exist in the output
pages = {p.relative_to(DOCS).as_posix() for p in DOCS.rglob("*.html")} - {"index.html"}
linked = set(re.findall(r'class="leaf" href="#([^"]+)"', text.replace("&amp;", "&")))
import html as _h
linked = {_h.unescape(x) for x in linked}
for p in sorted(pages - linked):
    errors.append(f"page not linked in sidebar: {p}")
for p in sorted(linked - pages):
    errors.append(f"sidebar links to unknown page: {p}")
for p in sorted(pages):
    if not (OUT / p).is_file():
        errors.append(f"missing in _site: {p}")

# title map is valid JSON and matches the pages
m = re.search(r"var TITLES=(\{.*?\});\n", text, re.S)
if not m:
    errors.append("TITLES map not found in index.html")
else:
    try:
        titles = json.loads(m.group(1))
        if set(titles) != pages:
            errors.append("TITLES map does not match the pages in docs/")
    except ValueError as e:
        errors.append(f"TITLES is not valid JSON: {e}")

# each pinout page needs a <title> and must be a complete HTML document
for p in sorted(pages):
    src = (DOCS / p).read_text(encoding="utf-8")
    if not re.search(r"<title>.+?</title>", src, re.S):
        errors.append(f"{p}: no <title> (the file name would be used as link text)")
    if "</html>" not in src.lower():
        errors.append(f"{p}: incomplete HTML (no closing </html>)")

# the inline scripts of index.html must parse
scripts = re.findall(r"<script>(.*?)</script>", text, re.S)
for i, js in enumerate(scripts):
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
        f.write(js)
    r = subprocess.run(["node", "--check", f.name], capture_output=True, text=True)
    if r.returncode:
        errors.append(f"index.html script #{i + 1} has a syntax error:\n{r.stderr}")

if errors:
    print("Site check FAILED:")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print(f"Site check passed: {len(pages)} page(s), {len(scripts)} script(s)")
