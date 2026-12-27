"""Laufzeiten aus Wikidata (CC0) passend zu data/suche.json. Schreibt data/min.json: {"n":Anzahl,"m":[Minuten je Zeile, 0 = unbekannt]}.
Nach jedem neuen data/suche.json einmal ausführen: python3 tools/minuten.py"""
import json, sys, time, urllib.parse, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from sync import ROOT, norm
UA = {"User-Agent": "Popcoernchen/1.0 (privates Hobbyprojekt; github.com/Powernozl/filmpass)", "Accept": "application/sparql-results+json"}
S = json.loads((ROOT / "data/suche.json").read_text("utf-8")); X = {}
for i, x in enumerate(S): X.setdefault((norm(x[0]), x[1]), []).append(i)
M = [0] * len(S)
e = lambda t: '"' + t.replace("\\", " ").replace('"', '\\"') + '"'
def hol(T):
    q = 'SELECT ?l ?f (MIN(?m) AS ?x) (MIN(YEAR(?d)) AS ?y) WHERE{hint:Query hint:optimizer "None". VALUES ?l{' + " ".join(e(t) + l for t in T for l in ("@en", "@mul", "@de")) + "} ?f rdfs:label ?l. ?f wdt:P2047 ?m; wdt:P577 ?d.} GROUP BY ?l ?f"
    r = urllib.request.Request("https://query.wikidata.org/sparql", urllib.parse.urlencode({"query": q}).encode(), UA)
    return json.load(urllib.request.urlopen(r, timeout=70))["results"]["bindings"]
T = list(dict.fromkeys(x[0] for x in S))
for a in range(0, len(T), 150):
    for v in range(5):
        try:
            for r in hol(T[a:a + 150]):
                try: m = round(float(r["x"]["value"])); y = int(r["y"]["value"])
                except ValueError: continue  # unbekannter Wert
                if 20 <= m < 900:
                    for d in (0, -1, 1):
                        for i in X.get((norm(r["l"]["value"]), y + d), []): M[i] = M[i] or m
            break
        except Exception as f: print(a, f, flush=True); time.sleep(15 * (v + 1))
    if a % 3000 == 0: print(a, sum(1 for x in M if x), flush=True)
    time.sleep(1.2)
(ROOT / "data/min.json").write_text(json.dumps({"n": len(S), "m": M}, separators=(",", ":")), "utf-8"); print("FERTIG", sum(1 for x in M if x), "von", len(S))
