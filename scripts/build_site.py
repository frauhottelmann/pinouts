#!/usr/bin/env python3
"""Copy docs/ to _site/ and generate _site/index.html listing every pinout HTML."""
import html, re, shutil, sys
from collections import defaultdict
from pathlib import Path

SRC, OUT = Path("docs"), Path("_site")

if OUT.exists():
    shutil.rmtree(OUT)
shutil.copytree(SRC, OUT)

groups = defaultdict(list)
for page in sorted(SRC.rglob("*.html")):
    rel = page.relative_to(SRC)
    if rel.as_posix() == "index.html":
        continue
    m = re.search(r"<title>(.*?)</title>", page.read_text(encoding="utf-8"), re.S | re.I)
    title = html.unescape(m.group(1).strip()) if m else page.stem
    # group by the two folders above the board folder, e.g. "mainboard / Bigtreetech"
    parts = rel.parts[:-1]
    group = " / ".join(parts[:2]) if len(parts) > 1 else (parts[0] if parts else "Other")
    groups[group].append((title, rel.as_posix()))

if not groups:
    sys.exit("No pinout HTML files found in docs/")

sections = []
for group, items in sorted(groups.items()):
    lis = "\n".join(
        f'<li><a href="{html.escape(href)}">{html.escape(t)}</a></li>'
        for t, href in sorted(items)
    )
    sections.append(f"<h2>{html.escape(group)}</h2>\n<ul>\n{lis}\n</ul>")

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pinouts</title>
<style>
:root{{--bg:#fff;--text:#1a1a1a;--muted:#666;--border:#e5e5e5;--link:#2563eb;color-scheme:light dark}}
@media(prefers-color-scheme:dark){{:root{{--bg:#131313;--text:#e0e0e0;--muted:#999;--border:#333;--link:#60a5fa}}}}
body{{font-family:system-ui,sans-serif;background:var(--bg);color:var(--text);max-width:42rem;margin:2rem auto;padding:0 1rem;line-height:1.5}}
h1{{margin-bottom:.25rem}}
p.sub{{color:var(--muted);margin-top:0}}
h2{{font-size:1.1rem;margin:2rem 0 .5rem;border-bottom:1px solid var(--border);padding-bottom:.25rem}}
ul{{list-style:none;padding:0;margin:0}}
li{{padding:.25rem 0}}
a{{color:var(--link)}}
</style>
</head>
<body>
<h1>Pinouts</h1>
<p class="sub">A small collection of interactive pinouts for common 3D printer hardware.</p>
{chr(10).join(sections)}
<p class="sub" style="margin-top:3rem"><a href="https://github.com/frauhottelmann/pinouts">Source on GitHub</a></p>
</body>
</html>
"""
(OUT / "index.html").write_text(page, encoding="utf-8")
print(f"Built {OUT}/index.html with {sum(len(v) for v in groups.values())} pinout(s)")
