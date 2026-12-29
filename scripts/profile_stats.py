import json
import os
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

def request(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "Authorization": "Bearer " + os.environ["GH_TOKEN"],
        "Accept": "application/vnd.github+json",
        "User-Agent": "Gear-I-profile-dashboard"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)

repos = []
for page in range(1, 101):
    batch = request(f"/users/Gear-I/repos?type=owner&per_page=100&page={page}")
    repos.extend(batch)
    if len(batch) < 100:
        break
originals = [r for r in repos if not r["fork"] and not r["archived"] and not r["private"]]
languages = Counter(r["language"] for r in originals if r["language"])
stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="640" height="270" viewBox="0 0 640 270" role="img" aria-label="Public repository statistics">',
         '<rect x="1" y="1" width="638" height="268" rx="14" fill="#0d1117" stroke="#30363d"/>',
         '<g font-family="system-ui,sans-serif" fill="#e6edf3">',
         '<text x="24" y="36" font-size="21" font-weight="bold">Public repository stats</text>']
metrics = [("Original repositories", len(originals)), ("Public forks", sum(r["fork"] for r in repos)),
           ("Stars on originals", sum(r["stargazers_count"] for r in originals)),
           ("Forks of originals", sum(r["forks_count"] for r in originals))]
for i,(label,value) in enumerate(metrics):
    x=24+(i%2)*304
    y=62+(i//2)*57
    parts.append(f'<rect x="{x}" y="{y}" width="288" height="48" rx="7" fill="#161b22"/>')
    parts.append(f'<text x="{x+10}" y="{y+20}" font-size="13" fill="#b1bac4">{label}</text>')
    parts.append(f'<text x="{x+276}" y="{y+33}" font-size="23" fill="#22d3ee" text-anchor="end">{value}</text>')
lang = " · ".join(f"{k} ({v})" for k,v in languages.most_common(4)) or "No language data"
parts.append('<text x="24" y="194" font-size="13" fill="#a78bfa">Primary languages by repository count</text>')
parts.append(f'<text x="24" y="216" font-size="13">{escape(lang)}</text>')
parts.append(f'<text x="24" y="249" font-size="11" fill="#8b949e">Public, non-archived originals for stars and languages · {stamp}</text></g></svg>')
Path("assets").mkdir(exist_ok=True)
Path("assets/repo-stats.svg").write_text("\n".join(parts)+"\n", encoding="utf-8")
releases = []
for r in originals:
    if r["name"].lower() == "gear-i":
        continue
    for rel in request(f"/repos/Gear-I/{r['name']}/releases?per_page=3"):
        if not rel["draft"] and rel.get("published_at"):
            releases.append((rel["published_at"], r["name"], rel["tag_name"], rel["html_url"]))
releases.sort(reverse=True)
def clean(s):
    return escape(str(s)[:65])
parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="640" height="250" viewBox="0 0 640 250" role="img" aria-label="Latest public releases">',
         '<rect x="1" y="1" width="638" height="248" rx="14" fill="#0d1117" stroke="#30363d"/>',
         '<g font-family="system-ui,sans-serif" fill="#e6edf3"><text x="24" y="36" font-size="21" font-weight="bold">Latest releases</text>']
for i,(date,name,tag,url) in enumerate(releases[:4]):
    y=70+i*42
    parts.append(f'<text x="24" y="{y}" font-size="15" fill="#22d3ee">{clean(name)} · {clean(tag)}</text>')
    parts.append(f'<text x="24" y="{y+17}" font-size="11" fill="#8b949e">{date[:10]}</text>')
if not releases:
    parts.append('<text x="24" y="75" font-size="14">No public releases found.</text>')
parts.append('</g></svg>')
Path("assets/releases.svg").write_text("\n".join(parts)+"\n", encoding="utf-8")
