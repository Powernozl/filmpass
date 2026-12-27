"""Kategorien für „Kenn ich“ aus Wikidata (CC0), passend zu data/suche.json. Schreibt data/kennen.json: {"n":Anzahl,"k":{Kategorie:[Zeilennummern, bekannteste zuerst]}}.
Nach jedem neuen data/suche.json einmal ausführen: python3 tools/kennen.py"""
import json, sys, time, urllib.parse, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from sync import ROOT, norm
UA = {"User-Agent": "Popcoernchen/1.0 (privates Hobbyprojekt; github.com/Powernozl/filmpass)", "Accept": "application/sparql-results+json"}
S = json.loads((ROOT / "data/suche.json").read_text("utf-8")); X = {}
for i, x in enumerate(S):
    for t in {norm(x[0]), norm(x[2] or x[0])}: X.setdefault((t, x[1]), []).append(i)
def hol(wo, ab):
    q = f'''SELECT ?f (SAMPLE(?e) AS ?t) (SAMPLE(?u) AS ?t2) (SAMPLE(?g) AS ?t3) (MIN(YEAR(?d)) AS ?y) (MAX(?i) AS ?n) WHERE{{hint:Query hint:optimizer "None". {wo} ?f wikibase:sitelinks ?i. FILTER(?i>={ab}) ?f wdt:P57 ?r; wdt:P577 ?d.
OPTIONAL{{?f rdfs:label ?e FILTER(LANG(?e)="en")}} OPTIONAL{{?f rdfs:label ?u FILTER(LANG(?u)="mul")}} OPTIONAL{{?f rdfs:label ?g FILTER(LANG(?g)="de")}}}} GROUP BY ?f'''
    for v in range(5):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request("https://query.wikidata.org/sparql", urllib.parse.urlencode({"query": q}).encode(), UA), timeout=75))["results"]["bindings"]; break
        except Exception as f: print(" ", f, flush=True); time.sleep(12 * (v + 1)); r = []
    o = {}
    for x in r:
        for t in ("t", "t2", "t3"):
            if t in x:
                for d in (0, -1, 1):
                    for i in X.get((norm(x[t]["value"]), int(x["y"]["value"]) + d), []): o[i] = max(o.get(i, 0), int(x["n"]["value"]))
    time.sleep(1.5); return o
g = lambda *q: "VALUES ?z{" + " ".join("wd:" + x for x in q) + "} ?f wdt:P136 ?z."
Q = {"kinder": (g("Q2143665", "Q1361932"), 8), "anim": ("VALUES ?z{wd:Q202866 wd:Q29168811} {?f wdt:P31 ?z} UNION {?f wdt:P136 ?z}", 15), "komoedie": (g("Q157443"), 22), "liebe": (g("Q860626", "Q1054574"), 18), "action": (g("Q188473", "Q319221"), 22),
     "scifi": (g("Q471839", "Q157394", "Q1535153"), 20), "horror": (g("Q200092"), 15), "thriller": (g("Q2484376", "Q959790"), 22), "weihn": (g("Q28026639"), 5), "musik": (g("Q842256"), 12), "teen": (g("Q1146335"), 10),
     "reihe": ("?f wdt:P179 ?z.", 22), "oscar": ("?f wdt:P166 wd:Q102427.", 1), "deutsch": ("?f wdt:P364 wd:Q188; wdt:P495 wd:Q183.", 3)}
Z = Path("/tmp/kennen-zwischen.json"); K = json.loads(Z.read_text()) if Z.exists() else {}; K = {k: {int(i): n for i, n in v.items()} for k, v in K.items()}
del Q["deutsch"]
for k, (w, ab) in Q.items():
    if not K.get(k): K[k] = hol(w, ab); print(k, len(K[k]), flush=True); Z.write_text(json.dumps(K))
aus = {k: [i for i, n in sorted(v.items(), key=lambda a: -a[1]) if S[i][1] >= 1937 and "Bad Cat" not in S[i][0]][:700] for k, v in K.items() if k in Q}
# Deutschsprachige Kinofilme stehen oft nicht im Index, deshalb kommen fehlende als eigene Zeile dazu
def frage(q):
    for v in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request("https://query.wikidata.org/sparql", urllib.parse.urlencode({"query": q}).encode(), UA), timeout=75))["results"]["bindings"]
        except Exception as f: print(" ", f, flush=True); time.sleep(12 * (v + 1))
    return []
F = {}
for a, b in ((1959, 1975), (1976, 1989), (1990, 1999), (2000, 2005), (2006, 2010), (2011, 2015), (2016, 2020), (2021, 2026)):
    for x in frage(f'''SELECT ?f (MIN(YEAR(?d)) AS ?y) (MAX(?i) AS ?n) (SAMPLE(?g) AS ?t) (GROUP_CONCAT(DISTINCT ?rn;separator="|") AS ?r) (GROUP_CONCAT(DISTINCT STR(?z);separator="|") AS ?ge) WHERE{{hint:Query hint:optimizer "None". ?f wdt:P364 wd:Q188. ?f wdt:P495 wd:Q183. ?f wdt:P577 ?d. FILTER(YEAR(?d)>={a} && YEAR(?d)<={b}) ?f wikibase:sitelinks ?i. FILTER(?i>=3) FILTER NOT EXISTS{{?f wdt:P31 wd:Q506240}} ?f wdt:P57 ?p. ?p rdfs:label ?rn FILTER(LANG(?rn) IN("de","mul")) ?f rdfs:label ?g FILTER(LANG(?g) IN("de","mul")) OPTIONAL{{?f wdt:P136 ?z}}}} GROUP BY ?f'''): F[x["f"]["value"]] = x
    print(a, len(F), flush=True); time.sleep(2)
R = []
for x in F.values():
    t, y = x["t"]["value"], int(x["y"]["value"]); i = next((i for d in (0, -1, 1) for i in X.get((norm(t), y + d), [])), None)
    R.append((int(x["n"]["value"]), i if i is not None else [t[:120], y, "", "DE", ", ".join(x["r"]["value"].split("|")[:2])[:80], ""], x.get("ge", {}).get("value", "")))
R = [r for r in R if not isinstance(r[1], int) or S[r[1]][3] in ("DE", "AT", "CH", "CZ")]  # ohne US-Koproduktionen
R.sort(key=lambda r: -r[0]); hat = lambda r, *q: any(x + "|" in r[2] + "|" for x in q)
def liste(f):
    o = []
    for r in R:
        if f(r) and r[1] not in o: o.append(r[1])
    return o[:500]
kind = lambda r: hat(r, "Q2143665", "Q1361932")
aus["dekind"] = liste(kind); aus["dekom"] = liste(lambda r: hat(r, "Q157443", "Q860626", "Q40831", "Q20656232") and not kind(r)); aus["deutsch"] = liste(lambda r: True)
(ROOT / "data/kennen.json").write_text(json.dumps({"n": len(S), "k": aus}, ensure_ascii=False, separators=(",", ":")), "utf-8")
for k, v in aus.items(): print(k, len(v), [(S[i][2] or S[i][0]) if isinstance(i, int) else i[0] for i in v[:14]])
