"""Schreibt data/suche.json aus den Wikidata-Ergebnissen (Aufruf: python3 tools/suche.py idx.json).
Zeile: [englischer Titel, Jahr, deutscher Titel falls anders, Land, Regie, w Frau(en) m Mann g gemischt]"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from sync import ROOT, norm
W, M = {"Q6581072", "Q1052281"}, "Q6581097"; R = []
for x in json.load(open(sys.argv[1]))["d"].values():
    t = x.get("e") or x.get("m") or x.get("g")
    if not t or not x.get("y"): continue
    de = x.get("g") or ""; C = [c for c in x.get("cc", "").split("|") if c]; G = {g.rsplit("/", 1)[-1] for g in x.get("gs", "").split("|") if g}
    R.append((int(x.get("n") or 0), [t[:120], int(x["y"]), de[:120] if norm(de) != norm(t) else "", "US" if "US" in C else C[0] if C else "", ", ".join(x.get("dir", "").split("|")[:3])[:80], "" if not G else "w" if G <= W else "m" if G == {M} else "g" if G & W else ""]))
R.sort(key=lambda r: -r[0])
(ROOT / "data/suche.json").write_text("[" + ",\n".join(json.dumps(r[1], ensure_ascii=False, separators=(",", ":")) for r in R) + "]", "utf-8"); print(len(R), "Filme im Suchindex")
