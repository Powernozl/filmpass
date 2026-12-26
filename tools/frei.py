"""Langfilme, die frei lizenziert oder gemeinfrei vollständig bei Wikimedia Commons liegen -> data/frei.json
Zuordnung über Wikidata (CC0), Eigenschaft „Video“ (P10). Commons nimmt nur frei nutzbare Dateien auf.
Trailer und Ausschnitte fallen weg, weil Dateilänge und Filmlänge zusammenpassen müssen. Von Hand: python3 tools/frei.py"""
import json, os, re, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sync import OLD, ROOT, UA, sparql
R = sparql("SELECT ?f (GROUP_CONCAT(DISTINCT STR(?v);separator='|') AS ?vi) (MIN(YEAR(?d)) AS ?y) (SAMPLE(?du) AS ?m) WHERE{?f wdt:P31/wdt:P279* wd:Q11424; wdt:P10 ?v; wdt:P577 ?d. OPTIONAL{?f wdt:P2047 ?du}} GROUP BY ?f")
name = lambda u: urllib.parse.unquote(u.rsplit("/", 1)[-1]).replace("_", " ")
N = sorted({name(v) for r in R for v in r["vi"].split("|")}); D = {}; print(len(R), "Filme,", len(N), "Dateien")
if os.path.exists(os.environ.get("CACHE", "-")): D = {k: tuple(v) for k, v in json.load(open(os.environ["CACHE"])).items()}
for i in range(0, 0 if D else len(N), 50):
    q = urllib.parse.urlencode({"action": "query", "format": "json", "maxlag": 5, "prop": "videoinfo", "viprop": "size|extmetadata", "viextmetadatafilter": "LicenseShortName", "titles": "|".join("File:" + n for n in N[i:i + 50])}).encode()
    for n in range(8):
        try: d = json.loads(urllib.request.urlopen(urllib.request.Request("https://commons.wikimedia.org/w/api.php", data=q, headers=UA), timeout=60).read()); assert "query" in d; break
        except Exception as e: print(i, str(e)[:60], flush=True); time.sleep(8 * (n + 1)); d = None
    for p in (d or {"query": {"pages": {}}})["query"]["pages"].values():
        v = (p.get("videoinfo") or [{}])[0]
        if v.get("duration"): D[p["title"][5:]] = (v["duration"] / 60, v.get("extmetadata", {}).get("LicenseShortName", {}).get("value", ""))
    time.sleep(1.5)
if os.environ.get("CACHE"): json.dump(D, open(os.environ["CACHE"], "w"))
F = {}
for r in R:
    m = float(r.get("m") or 0); b = max(((D[name(v)][0], name(v), D[name(v)][1]) for v in r["vi"].split("|") if name(v) in D), default=None)
    if b and b[0] >= 40 and (not m or b[0] >= .7 * m) and re.search(r"public domain|^cc|pd|attribution|gfdl", b[2], re.I): F[r["f"]] = {"y": int(r["y"]), "m": round(b[0]), "u": "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(b[1].replace(" ", "_")), "li": b[2], "c": {}, "own": set(), "d": {}, "g": set(), "l": "", "de": "", "s": "", "n": 0}
ids = sorted(F); print("Langfilme:", len(ids))
for i in range(0, len(ids), 80):
    v = "VALUES ?f{" + " ".join("wd:" + f for f in ids[i:i + 80]) + "}"
    for r in sparql("SELECT ?f ?s ?en ?de ?mu ?n WHERE{" + v + " ?f wikibase:sitelinks ?n. OPTIONAL{?f wdt:P6127 ?s} OPTIONAL{?f rdfs:label ?en. FILTER(LANG(?en)='en')} OPTIONAL{?f rdfs:label ?de. FILTER(LANG(?de)='de')} OPTIONAL{?f rdfs:label ?mu. FILTER(LANG(?mu)='mul')}}"): F[r["f"]].update(n=int(r["n"]), s=r.get("s", ""), l=r.get("en") or r.get("mu") or r.get("de") or "", de=r.get("de") or "")
    for r in sparql("SELECT ?f ?c ?iso ?d ?dl ?g ?na ?ge WHERE{" + v + " {?f wdt:P495 ?c. OPTIONAL{?c wdt:P297 ?iso}} UNION {?f wdt:P57 ?d. ?d rdfs:label ?dl. FILTER(LANG(?dl) IN('en','mul')) OPTIONAL{?d wdt:P21 ?g} OPTIONAL{?d wdt:P27 ?na}} UNION {?f wdt:P136 ?ge}}"):
        f = F[r["f"]]
        if "c" in r: f["c"][r["c"]] = OLD.get(r["c"]) or r.get("iso", "")
        if "d" in r: f["d"][r["d"]] = (r["dl"], r.get("g", ""))
        if "na" in r: f["own"].add(r["na"])
        if "ge" in r: f["g"].add(r["ge"])
    time.sleep(.5)
# Auch in Deutschland sicher frei? Regie, Drehbuch und Musik müssen alle seit mindestens 70 Jahren tot sein.
# Fehlt ein Todesjahr, bleibt der Film draußen. Was nur in den USA oder im Ursprungsland gemeinfrei ist, reicht nicht.
GRENZE = time.gmtime().tm_year - 71; TOT = {}
for i in range(0, len(ids), 80):
    for r in sparql("SELECT ?f ?p ?p2 (MAX(YEAR(?t)) AS ?j) WHERE{VALUES ?f{" + " ".join("wd:" + f for f in ids[i:i + 80]) + "} VALUES ?p2{wdt:P57 wdt:P58 wdt:P86} ?f ?p2 ?p. OPTIONAL{?p wdt:P570 ?t}} GROUP BY ?f ?p ?p2"): TOT.setdefault(r["f"], []).append(int(r["j"]) if r.get("j") else 9999)
    time.sleep(.5)
def frei_hier(f, w): return bool(TOT.get(f)) and max(TOT[f]) <= GRENZE
NICHT = {"The Birth of a Nation", "De Voortrekkers"}  # rassistische Propaganda
out = []
for f, w in F.items():
    if not frei_hier(f, w) or w["l"] in NICHT or ("DE" in w["c"].values() and 1933 <= w["y"] <= 1945): continue
    c = {a: b for a, b in w["c"].items() if re.fullmatch("[A-Z]{2}", b)}; own = sorted(b for a, b in c.items() if a in w["own"]); cc = own[0] if own else (sorted(c.values()) or [""])[0]
    G = {g for _, g in w["d"].values()}; W, M = {"Q6581072", "Q1052281"}, {"Q6581097"}
    if not w["l"] or not cc: continue
    x = "".join(a for a, b in (("s", "Q15180" in w["c"]), ("q", w["g"] & {"Q20442589", "Q85133165"}), ("h", w["g"] & {"Q200092", "Q853630", "Q1342372"}), ("a", w["g"] & {"Q20650540", "Q1107"}), ("d", w["g"] & {"Q93204"})) if b)
    out.append([w["l"], w["y"], cc, ", ".join(n for n, _ in w["d"].values())[:90], "" if not G or "" in G else "w" if G <= W else "m" if G <= M else "n" if not G & (W | M) else "g", x, w["u"], "Wikimedia Commons", "", w["m"], "doku" if "d" in x else "kino", w["de"] if w["de"] != w["l"] else "", w["s"], w["n"], w["li"]])
out.sort(key=lambda o: -o[13]); (ROOT / "data/frei.json").write_text(json.dumps([o[:14] for o in out], ensure_ascii=False, separators=(",", ":")), "utf-8")
from collections import Counter
print(len(out), Counter(o[2] for o in out).most_common(60)); print(Counter(o[14] for o in out).most_common(12)); print([(o[0], o[1], o[2]) for o in out if o[2]=='US'][:25]); print([(o[0], o[1], o[2]) for o in out if o[2]!='US'][:60])
