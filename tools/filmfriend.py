"""Filme bei filmfriend laut Wikidata (CC0, Eigenschaft P13910) -> data/ff.json
filmfriend verbietet, seine Seite automatisch auszulesen. Deshalb kommt hier alles nur aus Wikidata, filmfriend wird nur verlinkt."""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mediathek import GEN
from sync import OLD, ROOT, sparql
F = {}
for r in sparql("SELECT ?f ?i ?y ?s ?en ?de ?mu ?m ?n WHERE{?f wdt:P13910 ?i; wdt:P31/wdt:P279* wd:Q11424; wikibase:sitelinks ?n. OPTIONAL{?f wdt:P577 ?d. BIND(YEAR(?d) AS ?y)} OPTIONAL{?f wdt:P2047 ?m} OPTIONAL{?f wdt:P6127 ?s} OPTIONAL{?f rdfs:label ?en. FILTER(LANG(?en)='en')} OPTIONAL{?f rdfs:label ?de. FILTER(LANG(?de)='de')} OPTIONAL{?f rdfs:label ?mu. FILTER(LANG(?mu)='mul')}}"):
    f = F.setdefault(r["f"], {"y": 9999, "c": {}, "own": set(), "d": {}, "g": set()})
    if r.get("y", "").isdigit(): f["y"] = min(f["y"], int(r["y"]))
    f.update(i=r["i"], s=r.get("s", ""), n=int(r["n"]), t=r.get("en") or r.get("mu") or r.get("de") or "", de=r.get("de") or r.get("mu") or "", m=round(float(r.get("m") or 0)))
ids = sorted(F)
for i in range(0, len(ids), 80):
    v = "VALUES ?f{" + " ".join("wd:" + f for f in ids[i:i + 80]) + "}"
    for r in sparql("SELECT ?f ?c ?iso ?d ?dl ?g ?na ?ge WHERE{" + v + " {?f wdt:P495 ?c. OPTIONAL{?c wdt:P297 ?iso}} UNION {?f wdt:P57 ?d. ?d rdfs:label ?dl. FILTER(LANG(?dl) IN('en','mul')) OPTIONAL{?d wdt:P21 ?g} OPTIONAL{?d wdt:P27 ?na}} UNION {?f wdt:P136 ?ge}}"):
        f = F[r["f"]]
        if "c" in r: f["c"][r["c"]] = OLD.get(r["c"]) or r.get("iso", "")
        if "d" in r: f["d"][r["d"]] = (r["dl"], r.get("g", ""))
        if "na" in r: f["own"].add(r["na"])
        if "ge" in r: f["g"].add(r["ge"])
    time.sleep(.5)
out = []; W, M = {"Q6581072", "Q1052281"}, {"Q6581097"}
for w in F.values():
    if not w["t"] or w["y"] == 9999 or not re.fullmatch(r"[\w-]+", w["i"]): continue
    c = {a: b for a, b in w["c"].items() if re.fullmatch("[A-Z]{2}", b)}; own = sorted(b for a, b in c.items() if a in w["own"]); G = {g for _, g in w["d"].values()}
    x = "".join(a for a, b in (("s", "Q15180" in w["c"]), ("q", w["g"] & {"Q20442589", "Q85133165"}), ("h", w["g"] & {"Q200092", "Q853630", "Q1342372"}), ("a", w["g"] & {"Q20650540", "Q1107"}), ("d", w["g"] & {"Q93204"})) if b)
    out.append([w["t"], w["y"], own[0] if own else (sorted(c.values()) or [""])[0], ", ".join(n for n, _ in w["d"].values())[:90], "" if not G or "" in G else "w" if G <= W else "m" if G <= M else "n" if not G & (W | M) else "g", x, "https://www.filmfriend.de/de/movies/" + w["i"], "filmfriend", "", w["m"], "doku" if "d" in x else "kino", w["de"] if w["de"] != w["t"] else "", w["s"], w["n"], "/".join(list(dict.fromkeys(GEN[g] for g in GEN if g in w["g"]))[:4])])
if len(out) < 80: sys.exit("Zu wenige, alter Stand bleibt.")
out.sort(key=lambda o: -o[13]); (ROOT / "data/ff.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8"); print(len(out), len({o[2] for o in out}))
