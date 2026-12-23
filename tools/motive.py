"""Baut motive.js aus katalog/motive.txt und den Symbolen von game-icons.net (CC BY 3.0).
Aufruf: Symbole mit npm (@iconify-json/game-icons) holen, mit svgo verkleinern, dann python3 tools/motive.py <Pfad zu icons.json>"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from sync import ROOT, norm
IC = {k: v["body"] for k, v in json.load(open(sys.argv[1]))["icons"].items()}
T, W, G = {}, {}, {}
for l in (ROOT / "katalog/motive.txt").read_text("utf-8").splitlines():
    if not l.strip() or l[0] == "#": continue
    if l[0] == "@": k, v = l[1:].split(":", 1); G[k] = v.split(",")
    elif "=" in l: k, v = l.rsplit("=", 1); T[norm(k)] = v
    else: k, v = l.split(":", 1); W[k] = v
# Titelwörter, die genau so heißen wie ein Symbol
NO = set("and he hot join joint led like leg load make move mute person pull push run see share sing think time use usable walk well suicide amputation decapitation gibbet balkenkreuz stigmata syringe overdose terror".split()) | {x for x in "swastika".split()}
cat = json.loads(next(l for l in (ROOT / "data.js").read_text("utf-8").split("\n") if l.startswith("const CAT="))[10:].rstrip(";"))
for c in cat:
    for w in re.findall(r"[a-z]{3,}", c[0].lower()):
        for v in (w, w + "s", w[:-1] if w[-1] == "s" else w):
            if w not in W and v in IC and v not in NO: W[w] = v
use = sorted({*T.values(), *W.values(), *(x for v in G.values() for x in v)})
d = lambda b: b
J = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
(ROOT / "motive.js").write_text("/* Symbole: game-icons.net (Lorc, Delapouite und andere), CC BY 3.0, https://creativecommons.org/licenses/by/3.0/ */\nconst MOT=" + J({"t": T, "w": W, "g": G, "i": {k: d(IC[k]) for k in use}}) + ";\n", "utf-8")
hit = sum(1 for c in cat if norm(c[0]) in T or any(w in W for w in re.findall(r"[a-z]+", c[0].lower())))
print(len(use), "Symbole,", hit, "von", len(cat), "Filmen mit eigenem Motiv")
