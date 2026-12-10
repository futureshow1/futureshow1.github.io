#!/usr/bin/env python3
"""Dla pozycji z archive.org (osadzany odtwarzacz, start 6–10 s) pobiera listę plików MP3 z API metadanych
i zapisuje results/ia_tracks.json: {identyfikator: [{"name", "url"}]}. build_data.py zamienia wtedy embed na zwykły <audio>
(start ok. 1,5 s, gra też przy zgaszonym ekranie). Uruchomić raz po dodaniu nowych pozycji z archive.org."""
import json, re, sys, os, urllib.request, concurrent.futures as cf
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ids = set()
for f in ["tools/curated_links.json", "tools/curated_world.json", "tools/curated_pr.json", "tools/curated_uk_links.json"]:
    try: data = json.load(open(f))
    except FileNotFoundError: continue
    for e in data:
        for u in (e.get("embed") or "", e.get("url") or ""):
            m = re.search(r"archive\.org/(?:embed|details)/([^/?#]+)", u)
            if m: ids.add(m.group(1)); break
out_path = "results/ia_tracks.json"
out = json.load(open(out_path)) if os.path.exists(out_path) else {}
def fetch(i):
    d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://archive.org/metadata/{i}", headers={"User-Agent": "sluchowiska-build"}), timeout=60))
    files = [f for f in d.get("files", []) if f["name"].lower().endswith(".mp3")]
    # jedna wersja każdego nagrania: najlżejsza 64 kb/s, jeśli jest
    pref = [f for f in files if f.get("format") == "64Kbps MP3"] or [f for f in files if f.get("format") == "VBR MP3"] or [f for f in files if f.get("source") == "original"] or files
    pref.sort(key=lambda f: f["name"])
    return i, [{"name": (f.get("title") or re.sub(r"(_64kb)?\.mp3$", "", f["name"].rsplit("/", 1)[-1])).strip(), "url": f"https://archive.org/download/{i}/" + urllib.request.quote(f["name"])} for f in pref]
todo = sorted(i for i in ids if i not in out or "--all" in sys.argv)
with cf.ThreadPoolExecutor(8) as ex:
    for i, tr in ex.map(fetch, todo):
        out[i] = tr; print(f"{i}: {len(tr)} plików")
json.dump(out, open(out_path, "w"), ensure_ascii=False, indent=1)
print(len(out), "pozycji z archive.org;", sum(1 for v in out.values() if not v), "bez MP3")
