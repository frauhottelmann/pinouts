#!/usr/bin/env python3
"""Copy docs/ to _site/ and generate _site/index.html.

index.html is an app shell: a sidebar tree of all pinout pages (every *.html in
docs/) plus an iframe that shows the selected page. The selection lives in the
URL hash, e.g. /#Mainboards/Bigtreetech/Octopus/Octopus.html.
"""
import html, json, re, shutil, sys
from pathlib import Path

SRC, OUT = Path("docs"), Path("_site")

if OUT.exists():
    shutil.rmtree(OUT)
shutil.copytree(SRC, OUT)

pages = []
for page in sorted(SRC.rglob("*.html")):
    rel = page.relative_to(SRC)
    if rel.as_posix() == "index.html":
        continue
    m = re.search(r"<title>(.*?)</title>", page.read_text(encoding="utf-8"), re.S | re.I)
    title = html.unescape(m.group(1).strip()) if m else page.stem
    pages.append((rel, title))

if not pages:
    sys.exit("No pinout HTML files found in docs/")

# Folders holding exactly one page are collapsed (".../Octopus/Octopus.html" -> under "Bigtreetech").
per_dir = {}
for rel, _ in pages:
    per_dir[rel.parent] = per_dir.get(rel.parent, 0) + 1

tree = {}
for rel, title in pages:
    dirs = list(rel.parts[:-1])
    if dirs and per_dir[rel.parent] == 1:
        dirs.pop()
    node = tree
    for d in dirs:
        node = node.setdefault(d, {})
    node.setdefault("__pages__", []).append((title, rel.as_posix()))

e = html.escape

def render(node, top=False):
    out = ["<ul>"]
    for t, href in sorted(node.get("__pages__", [])):
        out.append(f'<li><a class="leaf" href="#{e(href)}" data-path="{e(href)}">{e(t)}</a></li>')
    for name in sorted(k for k in node if k != "__pages__"):
        out.append(f'<li><details open><summary>{e(name)}</summary>{render(node[name])}</details></li>')
    out.append("</ul>")
    return "".join(out)

def render_home(node, prefix=""):
    out = []
    for name in sorted(k for k in node if k != "__pages__"):
        items = node[name].get("__pages__", [])
        label = prefix + name
        if items:
            lis = "".join(f'<li><a href="#{e(h)}">{e(t)}</a></li>' for t, h in sorted(items))
            out.append(f"<h3>{e(label)}</h3><ul>{lis}</ul>")
        out.append(render_home(node[name], label + " / "))
    return "".join(out)

titles = {rel.as_posix(): t for rel, t in pages}

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pinouts</title>
<script>
/* Set theme before first paint. Choice: "auto" | "light" | "dark" (saved in localStorage). */
(function(){
  var c='auto';try{c=localStorage.getItem('pinouts-theme')||'auto'}catch(e){}
  var dark=c==='dark'||(c==='auto'&&matchMedia('(prefers-color-scheme:dark)').matches);
  document.documentElement.setAttribute('data-theme',dark?'dark':'light');
})();
</script>
<style>
:root{--bg:#fff;--panel:#f6f6f6;--text:#1a1a1a;--muted:#666;--border:#e1e1e1;--link:#2563eb;--active:rgba(59,130,246,.14);--bar-h:3rem;color-scheme:light}
:root[data-theme="dark"]{--bg:#131313;--panel:#1b1b1b;--text:#e0e0e0;--muted:#999;--border:#2e2e2e;--link:#60a5fa;--active:rgba(96,165,250,.18);color-scheme:dark}
*{box-sizing:border-box}
html,body{height:100%;margin:0}
body{font-family:system-ui,sans-serif;background:var(--bg);color:var(--text);display:flex;flex-direction:column;line-height:1.5}
header{height:var(--bar-h);flex:none;display:flex;align-items:center;gap:.75rem;padding:0 .75rem;border-bottom:1px solid var(--border);background:var(--panel)}
header h1{font-size:1.05rem;margin:0;flex:1}
header h1 a{color:inherit;text-decoration:none}
button,.btn{font:inherit;font-size:.85rem;color:var(--text);background:var(--bg);border:1px solid var(--border);border-radius:6px;padding:.25rem .65rem;cursor:pointer;text-decoration:none;white-space:nowrap}
button:hover,.btn:hover{border-color:var(--link)}
#open[hidden]{display:none}
.wrap{flex:1;display:flex;min-height:0;position:relative}
nav{width:18rem;flex:none;overflow:auto;padding:.75rem;border-right:1px solid var(--border);background:var(--panel)}
body.collapsed nav{display:none}
nav ul{list-style:none;margin:0;padding-left:.9rem}
nav>ul{padding-left:0}
nav summary{cursor:pointer;padding:.15rem 0;color:var(--muted);font-size:.85rem;font-weight:600}
nav a{display:block;color:var(--text);text-decoration:none;padding:.2rem .5rem;border-radius:5px;font-size:.92rem}
nav a:hover{background:var(--active)}
nav a.on{background:var(--active);color:var(--link);font-weight:600}
main{flex:1;min-width:0;position:relative}
iframe{width:100%;height:100%;border:0;display:block;background:var(--bg)}
#home{position:absolute;inset:0;overflow:auto;padding:1.5rem;max-width:42rem}
#home h2{margin:.2rem 0}
#home p{color:var(--muted);margin-top:0}
#home h3{font-size:1rem;margin:1.5rem 0 .3rem;border-bottom:1px solid var(--border);padding-bottom:.25rem}
#home ul{list-style:none;padding:0;margin:0}
#home a{color:var(--link)}
body.page #home{display:none}
body:not(.page) iframe{display:none}
@media(max-width:700px){
  nav{position:absolute;z-index:5;top:0;bottom:0;left:0;width:min(18rem,85vw);box-shadow:4px 0 16px rgba(0,0,0,.25)}
}
</style>
</head>
<body>
<header>
  <button id="menu" aria-label="Toggle menu" title="Toggle menu">&#9776;</button>
  <h1><a href="#">Pinouts</a></h1>
  <a id="open" class="btn" target="_blank" rel="noopener" hidden>Open in new tab &#8599;</a>
  <button id="theme" title="Theme: auto follows your system">Theme: Auto</button>
</header>
<div class="wrap">
  <nav id="nav">__TREE__</nav>
  <main>
    <section id="home">
      <h2>Pinouts</h2>
      <p>A small collection of interactive pinouts for common 3D printer hardware. Pick a board from the menu or below.</p>
      __HOME__
      <p style="margin-top:2.5rem"><a href="https://github.com/frauhottelmann/pinouts">Source on GitHub</a></p>
    </section>
    <iframe id="frame" title="Pinout" loading="lazy"></iframe>
  </main>
</div>
<script>
var TITLES=__TITLES__;
var root=document.documentElement,frame=document.getElementById('frame'),
    openBtn=document.getElementById('open'),themeBtn=document.getElementById('theme'),
    nav=document.getElementById('nav'),mq=matchMedia('(prefers-color-scheme:dark)'),
    narrow=matchMedia('(max-width:700px)');

/* ---- theme: auto / light / dark ---- */
var MODES=['auto','light','dark'];
function mode(){try{return localStorage.getItem('pinouts-theme')||'auto'}catch(e){return 'auto'}}
function applyTheme(){
  var m=mode(),dark=m==='dark'||(m==='auto'&&mq.matches),t=dark?'dark':'light';
  root.setAttribute('data-theme',t);
  themeBtn.textContent='Theme: '+m.charAt(0).toUpperCase()+m.slice(1);
  /* embedded pinout pages follow the parent's data-theme (same origin);
     postMessage covers the case where that is not accessible */
  try{frame.contentWindow.postMessage({pinconnectTheme:t},'*')}catch(e){}
}
themeBtn.onclick=function(){
  var next=MODES[(MODES.indexOf(mode())+1)%MODES.length];
  try{localStorage.setItem('pinouts-theme',next)}catch(e){}
  applyTheme();
};
mq.addEventListener('change',applyTheme);
frame.addEventListener('load',applyTheme);

/* ---- routing via URL hash ---- */
function route(){
  var p=decodeURIComponent(location.hash.slice(1));
  var known=Object.prototype.hasOwnProperty.call(TITLES,p);
  document.body.classList.toggle('page',known);
  [].forEach.call(nav.querySelectorAll('a.leaf'),function(a){
    a.classList.toggle('on',a.dataset.path===p);
  });
  if(known){
    var src=p.split('/').map(encodeURIComponent).join('/');
    if(frame.getAttribute('src')!==src)frame.setAttribute('src',src);
    openBtn.href=src;openBtn.hidden=false;
    document.title=TITLES[p]+' – Pinouts';
    if(narrow.matches)document.body.classList.add('collapsed');
  }else{
    frame.removeAttribute('src');openBtn.hidden=true;document.title='Pinouts';
  }
}
addEventListener('hashchange',route);

/* ---- menu ---- */
document.getElementById('menu').onclick=function(){document.body.classList.toggle('collapsed')};
if(narrow.matches)document.body.classList.add('collapsed');

applyTheme();route();
</script>
</body>
</html>
"""

page = (TEMPLATE
        .replace("__TREE__", render(tree, True))
        .replace("__HOME__", render_home(tree))
        .replace("__TITLES__", json.dumps(titles).replace("</", "<\\/")))
(OUT / "index.html").write_text(page, encoding="utf-8")
print(f"Built {OUT}/index.html with {len(pages)} pinout(s)")
