"""Filme bei Streamingdiensten laut Wikidata (CC0) -> data/ff.json (filmfriend) und data/dienste.json (Netflix, Prime Video und andere)
filmfriend: Eigenschaft P13910. Andere Dienste: nur Eigenproduktionen laut Wikipedia-Kategorien, Details aus Wikidata. Bei eingekauften Filmen wechselt das Angebot zu oft, um es ohne lizenzierte Daten zu wissen.
Keine der Seiten wird ausgelesen, alle werden nur verlinkt."""
import json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mediathek import GEN
from sync import OLD, ROOT, sparql
UA = {"User-Agent": "Popcoernchen/1.0 (https://github.com/Powernozl/filmpass)"}
# Dienst -> Wikipedia-Kategorien der Eigenproduktionen, frühestes Jahr. HBO Max und Paramount+ fehlen bewusst: Die US-Listen gelten hier nicht.
DIENST = {"netflix": (["Netflix original films", "Netflix original documentary films"], 2014), "prime": (["Amazon Prime Video original films"], 2015), "disney": (["Disney+ original films"], 2019), "apple": ([], 2019)}
def wiki(**k):
    """Offizielle Wikipedia-Schnittstelle; wartet, wenn sie darum bittet"""
    k.update(action="query", format="json", maxlag=5)
    for n in range(7):
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(k), headers=UA), timeout=60).read())
            if "error" not in d: return d
            w = 6
        except urllib.error.HTTPError as e: w = int(e.headers.get("Retry-After") or 0) or 15 * (n + 1)
        except Exception: w = 10
        time.sleep(min(w, 120) + 1)
    return {}
F, DI = {}, defaultdict(str)
for r in sparql("SELECT ?f ?i WHERE{?f wdt:P13910 ?i; wdt:P31/wdt:P279* wd:Q11424}"): F[r["f"]] = {"i": r["i"]}
print("filmfriend:", len(F))
for k, (K, ab) in DIENST.items():
    for name in K:
        c = {}; m = 0
        while True:
            d = wiki(generator="categorymembers", gcmtitle="Category:" + name, gcmnamespace=0, gcmlimit=500, prop="pageprops", ppprop="wikibase_item", **c)
            for p in d.get("query", {}).get("pages", {}).values():
                q = p.get("pageprops", {}).get("wikibase_item")
                if q and not p["title"].startswith("List of"): m += 1; DI[q] = DI[q] or k; F.setdefault(q, {})
            time.sleep(2)
            c = d.get("continue") or {}
            if not c: break
        print(k, name, m, flush=True)
# Apple hat keine passende Kategorie: Filme, die laut Wikidata nur Apple TV verleiht oder zuerst gezeigt hat
A = "Q62446736"; L = {r["f"] for r in sparql(f"SELECT ?f WHERE{{?f wdt:P750 wd:{A}; wdt:P31 wd:Q11424}}")}; V = defaultdict(set)
for r in sparql("SELECT ?f ?v WHERE{?f wdt:P750 wd:" + A + "; wdt:P750 ?v}"): V[r["f"]].add(r["v"])
for f in {f for f in L if V[f] == {A}} | {r["f"] for r in sparql(f"SELECT ?f WHERE{{?f wdt:P449 wd:{A}; wdt:P31 wd:Q11424}}")}: DI[f] = DI[f] or "apple"; F.setdefault(f, {})
for w in F.values(): w.update(y=9999, c={}, own=set(), d={}, g=set(), nf="", s="", n=0, t="", de="", m=0)
ids = sorted(F)
for i in range(0, len(ids), 80):
    v = "VALUES ?f{" + " ".join("wd:" + f for f in ids[i:i + 80]) + "}"
    for r in sparql("SELECT ?f ?y ?s ?en ?de ?mu ?m ?n ?nf WHERE{" + v + " ?f wikibase:sitelinks ?n. OPTIONAL{?f wdt:P577 ?d. BIND(YEAR(?d) AS ?y)} OPTIONAL{?f wdt:P2047 ?m} OPTIONAL{?f wdt:P6127 ?s} OPTIONAL{?f wdt:P1874 ?nf} OPTIONAL{?f rdfs:label ?en. FILTER(LANG(?en)='en')} OPTIONAL{?f rdfs:label ?de. FILTER(LANG(?de)='de')} OPTIONAL{?f rdfs:label ?mu. FILTER(LANG(?mu)='mul')}}"):
        f = F[r["f"]]
        if r.get("y", "").isdigit(): f["y"] = min(f["y"], int(r["y"]))
        try: f["m"] = round(float(r.get("m") or 0))
        except ValueError: pass
        f.update(s=r.get("s", ""), nf=r.get("nf", f["nf"]), n=int(r["n"]), t=r.get("en") or r.get("mu") or r.get("de") or "", de=r.get("de") or r.get("mu") or "")
for i in range(0, len(ids), 80):
    v = "VALUES ?f{" + " ".join("wd:" + f for f in ids[i:i + 80]) + "}"
    for r in sparql("SELECT ?f ?c ?iso ?d ?dl ?g ?na ?ge WHERE{" + v + " {?f wdt:P495 ?c. OPTIONAL{?c wdt:P297 ?iso}} UNION {?f wdt:P57 ?d. ?d rdfs:label ?dl. FILTER(LANG(?dl) IN('en','mul')) OPTIONAL{?d wdt:P21 ?g} OPTIONAL{?d wdt:P27 ?na}} UNION {?f wdt:P136 ?ge}}"):
        f = F[r["f"]]
        if "c" in r: f["c"][r["c"]] = OLD.get(r["c"]) or r.get("iso", "")
        if "d" in r: f["d"][r["d"]] = (r["dl"], r.get("g", ""))
        if "na" in r: f["own"].add(r["na"])
        if "ge" in r: f["g"].add(r["ge"])
    time.sleep(.5)
W, M = {"Q6581072", "Q1052281"}, {"Q6581097"}; J = time.gmtime().tm_year
def zeile(w, u, name):
    c = {a: b for a, b in w["c"].items() if re.fullmatch("[A-Z]{2}", b)}; own = sorted(b for a, b in c.items() if a in w["own"]); G = {g for _, g in w["d"].values()}
    x = "".join(a for a, b in (("s", "Q15180" in w["c"]), ("q", w["g"] & {"Q20442589", "Q85133165"}), ("h", w["g"] & {"Q200092", "Q853630", "Q1342372"}), ("a", w["g"] & {"Q20650540", "Q1107"}), ("d", w["g"] & {"Q93204"})) if b)
    return [w["t"], w["y"], own[0] if own else (sorted(c.values()) or [""])[0], ", ".join(n for n, _ in w["d"].values())[:90], "" if not G or "" in G else "w" if G <= W else "m" if G <= M else "n" if not G & (W | M) else "g", x, u, name, "", w["m"], "doku" if "d" in x else "kino", w["de"] if w["de"] != w["t"] else "", w["s"], w["n"], "/".join(list(dict.fromkeys(GEN[g] for g in GEN if g in w["g"]))[:4])]
def link(k, w):
    q = urllib.parse.quote(w["de"] or w["t"])
    return {"netflix": f"https://www.netflix.com/title/{w['nf']}" if w["nf"].isdigit() else f"https://www.netflix.com/search?q={q}", "prime": f"https://www.primevideo.com/search?phrase={q}", "disney": "https://www.disneyplus.com/de-de", "apple": f"https://tv.apple.com/de/search?term={q}"}[k]
gut = [(f, w) for f, w in F.items() if w["t"] and w["y"] <= J and w["d"]]
ff = [zeile(w, "https://www.filmfriend.de/de/movies/" + w["i"], "filmfriend") for f, w in gut if re.fullmatch(r"[\w-]+", w.get("i", ""))]
di = [zeile(w, link(DI[f], w), DI[f]) for f, w in gut if DI[f] and w["y"] >= DIENST[DI[f]][1] and (not w["m"] or w["m"] >= 40)]
p = ROOT / "data/dienste.json"; alt = json.loads(p.read_text("utf-8")) if p.exists() else []
for k in DIENST:  # Quelle ausgefallen: alten Stand dieses Dienstes behalten
    n, a = sum(o[7] == k for o in di), [o for o in alt if o[7] == k]
    if n < .7 * len(a): di = [o for o in di if o[7] != k] + a; print(k, "alter Stand bleibt")
for name, l, mind in (("ff", ff, 80), ("dienste", di, 200)):
    print(name, len(l), len({o[2] for o in l}))
    if len(l) >= mind: l.sort(key=lambda o: -o[13]); (ROOT / f"data/{name}.json").write_text(json.dumps(l, ensure_ascii=False, separators=(",", ":")), "utf-8")
