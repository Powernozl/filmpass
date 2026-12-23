"""Fügt katalog/themen.txt, katalog/listen.txt und die Hauptpreise der großen Festivals in data.js ein.
Aufruf: python3 tools/katalog.py   (mehrfach ausführbar, überschreibt nichts Vorhandenes)"""
import json, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from sync import ROOT, norm, sparql, wikidata, meta_wikidata
p = ROOT / "data.js"; L = p.read_text("utf-8").split("\n")
def var(n):
    i = next(i for i, l in enumerate(L) if l.startswith(f"const {n}="))
    return i, json.loads(L[i][len(n) + 7:].rstrip(";"))
ic, CAT = var("CAT"); il, LISTS = var("LISTS")
IX = {}
for i, c in enumerate(CAT): IX.setdefault(norm(c[0]), []).append(i)
def find(t, y=0, tol=1):
    c = [i for i in IX.get(norm(t), []) if not y or abs(CAT[i][1] - y) <= tol]
    return min(c, key=lambda i: abs(CAT[i][1] - y) if y else 0) if c else None
def add(t, y, cc="", d="", g="", x="", u=""):
    i = find(t, y)
    if i is None:
        i = len(CAT); CAT.append([t, y, cc, d, g, x, u]); IX.setdefault(norm(t), []).append(i)
    else:
        c = CAT[i]
        for k, v in ((2, cc), (3, d), (4, g)): c[k] = c[k] or v
        c[5] = "".join(dict.fromkeys(c[5] + x))
    return i
# Titel so benennen, wie Letterboxd sie heute führt
for old, y, neu in (("Strangers in Good Company", 1990, "The Company of Strangers"), ("A Silent Voice", 2016, "A Silent Voice: The Movie"), ("Doukyusei: Classmates", 2016, "Dou kyu sei – Classmates"), ("Laapataa Ladies", 2023, "Lost Ladies"), ("Gett", 2014, "Gett: The Trial of Viviane Amsalem"), ("October", 1927, "October (Ten Days that Shook the World)")):
    i = find(old, y)
    if i is not None: IX[norm(old)].remove(i); CAT[i][0] = neu; IX.setdefault(norm(neu), []).append(i)
def lines(f): return [l.split("|") for l in (ROOT / "katalog" / f).read_text("utf-8").splitlines() if l.strip() and l[0] != "#"]
for t, y, cc, d, g, x in lines("themen.txt"): add(t, int(y), cc, d, g, x)
PL = []
for k, n, h, u, f in lines("listen.txt"):
    ids = []
    for t in f.split(";"):
        t, _, y = t.partition("#"); i = find(t, int(y or 0))
        if i is None: print("fehlt im Katalog:", n, t)
        else: ids.append(i)
    LISTS[k] = ids; PL.append([k, n, h, u])
for k, q in (("baer", "Q154590"), ("palme", "Q179808"), ("loewe", "Q209459")):
    r = sparql("SELECT ?f (SAMPLE(?l) AS ?t) (MIN(?y) AS ?yy) (SAMPLE(?m) AS ?id) WHERE{?f wdt:P166 wd:%s; wdt:P31/wdt:P279* wd:Q11424; wdt:P577 ?d. BIND(YEAR(?d) AS ?y) ?f rdfs:label ?l. FILTER(LANG(?l)=\"en\") OPTIONAL{?f wdt:P4947 ?m}} GROUP BY ?f" % q)
    m = wikidata([x["id"] for x in r if x.get("id")])
    ids = [add(x["t"], int(x["yy"]), *(m.get(x.get("id", "")) or ["", "", "", ""])) for x in r]
    LISTS[k] = sorted(dict.fromkeys(ids), key=lambda i: -CAT[i][1]); print(k, len(LISTS[k]))
miss = {norm(c[0]) + str(c[1]): i for i, c in enumerate(CAT) if not c[2] or not c[3]}
m = meta_wikidata({k: (CAT[i][0], CAT[i][1]) for k, i in miss.items()}, {})
w = wikidata([o["id"] for o in m.values() if o["id"]])
for k, o in m.items():
    v = w.get(o["id"])
    if v: add(CAT[miss[k]][0], CAT[miss[k]][1], *v)
print("ohne Land:", [c[0] for c in CAT if not c[2]])
J = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
L[ic] = f"const CAT={J(CAT)};"; L[il] = f"const LISTS={J(LISTS)};"
L = [l for l in L if not l.startswith("const PLIST=")] ; L.append(f"const PLIST={J(PL)};")
p.write_text("\n".join(L), "utf-8"); print(len(CAT), "Filme im Katalog")
