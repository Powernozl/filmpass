"""Holt die öffentlichen RSS-Feeds aller Mitspielenden von Letterboxd und schreibt data/feeds.json.
Zusatzdaten (Cast, Genres, Themen, Studios) landen in data/meta.json, nur aus Wikidata.
Gelesen werden nur Profile von Personen, die sich selbst angemeldet haben.
Die TMDB-API wird nicht genutzt, siehe TMDB.md.
Läuft automatisch über .github/workflows/sync.yml."""
import html, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
FS = "https://firestore.googleapis.com/v1/projects/offseason-d7bf8/databases/(default)/documents/"
UA = {"User-Agent": "Filmpass/1.0 (https://github.com/Powernozl/filmpass)"}
MAX = 60  # höchstens so viele Profile

def get(u, data=None, head=None):
    return urllib.request.urlopen(urllib.request.Request(u, data=data, headers={**UA, **(head or {})}), timeout=70).read()

def norm(s):
    """Muss dasselbe liefern wie norm() in app.js."""
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.category(c).startswith("M"))
    s = re.sub(r"^(the|a|an) ", "", s.replace("&", "and"))
    return "".join(c for c in s if unicodedata.category(c)[0] in "LN")

# Nur mit Einladung: Ist das Secret EINLADUNG gesetzt, liegt alles verschlüsselt in data/runde.txt (Gegenstück in net.js)
CODE = os.environ.get("EINLADUNG", "").strip().lower(); RUNDE = ROOT / "data/runde.txt"
def crypt():
    import base64, hashlib
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    a = AESGCM(hashlib.pbkdf2_hmac("sha256", CODE.encode(), b"popcoernchen-1", 200000))
    def enc(o): iv = os.urandom(12); return base64.b64encode(iv + a.encrypt(iv, json.dumps(o, ensure_ascii=False, separators=(",", ":")).encode(), None)).decode()
    def dec(s): b = base64.b64decode(s); return json.loads(a.decrypt(b[:12], b[12:], None))
    return enc, dec

# Falsch eingetragene Profile (als Prüfsumme). Sie bleiben draußen, solange sich niemand mit der Einladung neu damit anmeldet.
RAUS = {"90f59d438e83a02827d843cc"}
def weg(h): import hashlib; return hashlib.sha256(h.encode()).hexdigest()[:24] in RAUS

def fire(c):
    out, token = {}, ""
    while True:
        d = json.loads(get(FS + c + "?pageSize=300" + (f"&pageToken={token}" if token else "")))
        for x in d.get("documents", []): out[x["name"].rsplit("/", 1)[-1]] = {k: v.get("stringValue", "") for k, v in x.get("fields", {}).items()}
        token = d.get("nextPageToken", "")
        # „zzzz“: Abgleich eigener Geräte, für die Runde ohne Bedeutung. Steht am Ende der Liste.
        if any(k.startswith("zzzz") for k in out): return {k: v for k, v in out.items() if not k.startswith("zzzz")}
        if not token: return out

def players(db, dec=None):
    """-> (vollständig?, {Kennung: {handle, name, lb}}). lb ist der freiwillig verbundene Letterboxd-Name."""
    f = ROOT / "data/players.json"
    out = {p["handle"]: {"handle": p["handle"], "name": p.get("name", ""), "lb": p.get("lb", p["handle"])} for p in db.get("players") or (json.loads(f.read_text("utf-8")) if f.exists() else [])}
    full = True
    try:
        if not dec or not db.get("players"):  # offene Runde, oder erster Lauf nach dem Umstellen
            for h, x in fire("fp_players").items(): out.setdefault(h, {"handle": h, "name": x.get("name", ""), "lb": h})
    except Exception as e: print("Mitspielende aus Firebase nicht lesbar:", e); full = False
    if dec:
        try:
            R = []
            for x in fire("fp_x").values():
                try: v = dec(x["d"])
                except Exception: continue
                if v["c"] == "fp_players": h, t = v["i"].split("|"); R.append((int(t), h, v["o"]))
            for _, h, o in sorted(R, key=lambda r: r[0]): out[h] = {"handle": h, "name": str(o.get("name", ""))[:30], "lb": str(o.get("lb") or "")}
        except Exception as e: print("Neue Anmeldungen nicht lesbar:", str(e)[:80]); full = False
    neu = {h for _, h, _o in R} if dec and full else set()
    if not dec or full: out = {h: p for h, p in out.items() if not weg(h) or h in neu}
    short = db.setdefault("short", {})
    for p in out.values():  # Kurzlinks aus der Letterboxd-App (boxd.it) einmal auflösen
        c = p["lb"][1:] if re.fullmatch(r"~\w{2,12}", p["lb"]) else ""
        if c and c not in short:
            class Halt(urllib.request.HTTPRedirectHandler):
                def redirect_request(self, *a): return None
            try: urllib.request.build_opener(Halt).open(urllib.request.Request("https://boxd.it/" + c, headers=UA), timeout=20)
            except Exception as e:
                m = re.fullmatch(r"https://letterboxd\.com/(\w+)/?", (getattr(e, "headers", None) or {}).get("Location") or "")
                if m: short[c] = m[1].lower()
        if c in short: p["lb"] = short[c]
    ok = lambda s: re.fullmatch(r"[a-z0-9_]{2,30}", s)
    return full, dict([(h, p) for h, p in out.items() if ok(h) and not p["name"].startswith("*")][:MAX])

def sparql(q):
    for n in range(3):
        try:
            b = json.loads(get("https://query.wikidata.org/sparql", urllib.parse.urlencode({"query": q}).encode(), {"Accept": "application/sparql-results+json"}))["results"]["bindings"]
            return [{k: v["value"].rsplit("/", 1)[-1] if v["type"] == "uri" else v["value"] for k, v in x.items()} for x in b]
        except Exception as e:
            print("Wikidata:", str(e)[:80]); time.sleep(5 * (n + 1))
    return []

OLD = {"Q15180": "RU", "Q33946": "CZ", "Q16957": "DE", "Q713750": "DE", "Q36704": "RS", "Q83286": "RS"}
def wikidata(ids):
    """Film-Nummern aus dem RSS-Feed (bei Wikidata Eigenschaft P4947) -> [Land, Regie, Geschlecht, Themen]"""
    res = {}
    for i in range(0, len(ids), 40):
        v = " ".join(f'"{x}"' for x in ids[i:i + 40])
        F = {}
        for q in sparql('SELECT ?id ?c ?iso ?d ?dl ?g ?n ?ge WHERE{VALUES ?id{' + v + '} ?f wdt:P4947 ?id. '
             'OPTIONAL{?f wdt:P495 ?c. OPTIONAL{?c wdt:P297 ?iso}} '
             'OPTIONAL{?f wdt:P57 ?d. ?d rdfs:label ?dl. FILTER(LANG(?dl) IN("en","mul")) OPTIONAL{?d wdt:P21 ?g} OPTIONAL{?d wdt:P27 ?n}} '
             'OPTIONAL{?f wdt:P136 ?ge}}'):
            f = F.setdefault(q["id"], {"c": {}, "d": {}, "n": set(), "ge": set()})
            if "c" in q: f["c"][q["c"]] = OLD.get(q["c"]) or q.get("iso", "")
            if "d" in q: f["d"][q["d"]] = (q["dl"], q.get("g", ""))
            if "n" in q: f["n"].add(q["n"])
            if "ge" in q: f["ge"].add(q["ge"])
        for k, f in F.items():
            c = {a: b for a, b in f["c"].items() if re.fullmatch("[A-Z]{2}", b)}
            own = sorted(b for a, b in c.items() if a in f["n"])
            cc = "US" if "US" in own else own[0] if own else "US" if "US" in c.values() else (sorted(c.values()) or [""])[0]
            G = {g for _, g in f["d"].values()}
            W, M = {"Q6581072", "Q1052281"}, {"Q6581097"}
            g = "" if not G or "" in G else "w" if G <= W else "m" if G <= M else "n" if not G & (W | M) else "g"
            ge = f["ge"]
            x = "".join(l for l, on in (("s", "Q15180" in f["c"]), ("q", ge & {"Q20442589", "Q85133165"}), ("h", ge & {"Q200092", "Q853630", "Q1342372"}), ("a", ge & {"Q20650540", "Q1107"}), ("d", ge & {"Q93204"})) if on)
            res[k] = [cc, ", ".join(n for n, _ in f["d"].values())[:90], g, x]
    return res

# ---------- Zusatzdaten je Film ----------
def catalog():
    l = next(l for l in (ROOT / "data.js").read_text("utf-8").split("\n") if l.startswith("const CAT="))
    return [(c[0], c[1]) for c in json.loads(l[10:].rstrip(";"))]

GEN = [("Horror", r"horror|slasher|vampir|zombie|splatter"), ("Komödie", r"kom(ö|oe)die|comedy|satire|parodie|slapstick"), ("Science-Fiction", r"science.?fiction|dystop|cyberpunk"), ("Fantasy", r"fantasy|märchen"), ("Krimi", r"krimi|crime|gangster|detektiv|heist|gefängnis|prison"), ("Thriller", r"thriller"), ("Liebe", r"liebes|roman(ze|ce|tic|tik)|romcom"), ("Krieg", r"krieg|war film"), ("Western", r"western"), ("Action", r"action|kampfkunst|martial"), ("Abenteuer", r"abenteuer|adventure"), ("Animation", r"anim(e|ation|iert)|zeichentrick"), ("Doku", r"dokumentar|documentary"), ("Musik", r"musi(k|cal)"), ("Historisch", r"histor|biograf|biopic|biographical|kostüm|period"), ("Noir", r"noir"), ("Superhelden", r"superheld|superhero"), ("Coming-of-Age", r"coming.of.age|jugend|teen"), ("Sport", r"sport"), ("Drama", r"drama")]
def genres(s): return [n for n, r in GEN if re.search(r, s, re.I)][:5]

def meta_wikidata(films, tm):
    """films: {key:(Titel, Jahr)}, tm: {key: Film-Nummer aus dem RSS-Feed} -> {key: {...}}"""
    out, ent = {}, {}
    ks = [k for k in films if tm.get(k)]
    for i in range(0, len(ks), 60):
        by = {tm[k]: k for k in ks[i:i + 60]}
        for r in sparql("SELECT ?f ?m WHERE{VALUES ?m{" + " ".join(f'"{x}"' for x in by) + "} ?f wdt:P4947 ?m}"): ent.setdefault(by[r["m"]], (r["f"], r["m"]))
    ks = [k for k in films if k not in ent]
    for i in range(0, len(ks), 40):
        v = " ".join(json.dumps(films[k][0], ensure_ascii=False) + "@" + l for k in ks[i:i + 40] for l in ("en", "mul"))
        C = {}
        for r in sparql("SELECT ?l ?f ?y ?m WHERE{VALUES ?l{" + v + "} ?f rdfs:label ?l; wdt:P31/wdt:P279* wd:Q11424; wdt:P577 ?d. BIND(YEAR(?d) AS ?y) OPTIONAL{?f wdt:P4947 ?m}}"): C.setdefault(norm(r["l"]), {}).setdefault(r["f"], [set(), r.get("m", "")])[0].add(int(r["y"]))
        for k in ks[i:i + 40]:
            t, y = films[k]
            hit = [(f, m) for f, (ys, m) in C.get(norm(t), {}).items() if any(abs(a - y) <= 1 for a in ys)]
            if len(hit) == 1: ent[k] = hit[0]
    es = {f: k for k, (f, _) in ent.items()}
    L = list(es)
    for i in range(0, len(L), 30):
        v = "VALUES ?f{" + " ".join("wd:" + f for f in L[i:i + 30]) + "}"
        for f in L[i:i + 30]: out[es[f]] = {"w": f, "id": ent[es[f]][1], "c": [], "_g": set(), "s": [], "p": []}
        for r in sparql("SELECT ?f ?n ?s WHERE{" + v + " ?f wdt:P161 ?a. ?a wikibase:sitelinks ?s; rdfs:label ?n. FILTER(LANG(?n)=\"en\")} ORDER BY DESC(?s)"):
            c = out[es[r["f"]]]["c"]
            if len(c) < 10 and r["n"] not in c: c.append(r["n"])
        for r in sparql("SELECT ?f ?p ?n WHERE{" + v + " VALUES ?p{wdt:P136 wdt:P921 wdt:P272} ?f ?p ?a. ?a rdfs:label ?n. FILTER(LANG(?n)=\"de\")}"):
            o = out[es[r["f"]]]
            if r["p"] == "P136": o["_g"].add(r["n"])
            elif len(l := o["s" if r["p"] == "P921" else "p"]) < 8 and r["n"] not in l: l.append(r["n"])
        time.sleep(1)
    for o in out.values(): o["g"] = genres(" ".join(o.pop("_g")))
    return out

def text(s):
    s = re.sub(r"<p><img[^>]*></p>|<p><em>This review may contain spoilers\.</em></p>|<p>Watched on [^<]*</p>", "", s)
    s = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<br\s*/?>|</p>", "\n", s)))
    return re.sub(r"\n\s*\n+", "\n", s).strip()[:3000]

def main():
    p = ROOT / "data/feeds.json"; enc = dec = None
    if RUNDE.exists() and not CODE: sys.exit("Secret EINLADUNG fehlt, die Runde ist verschlüsselt")
    if CODE:
        if len(CODE) < 16: sys.exit("Der Code in EINLADUNG ist zu kurz, bitte den aus der App nehmen")
        enc, dec = crypt()
    if RUNDE.exists():
        try: db = dec(RUNDE.read_text("utf-8").strip())
        except Exception: sys.exit("Der Code in EINLADUNG passt nicht zu data/runde.txt")
    else: db = json.loads(p.read_text("utf-8")) if p.exists() else {"feeds": {}}
    if enc and "base" not in db:
        db["base"] = {f.stem: json.loads(f.read_text("utf-8")) for f in (ROOT / "p").glob("*.json") if f.stem != "short"}
        s = ROOT / "p/short.json"; db["short"] = json.loads(s.read_text("utf-8")) if s.exists() else {}
    meta, lists, errors, ok, new = db.setdefault("meta", {}), db.setdefault("lists", {}), {}, 0, 0
    L, T = "{https://letterboxd.com}", "{https://themoviedb.org}"
    full, P = players(db, dec); src = db.setdefault("src", {})
    for d in (db["feeds"], lists):  # wer sich abmeldet, verschwindet auch hier
        for h in [h for h in d if full and h not in P]: del d[h]
    for h, q in P.items():  # anderes Letterboxd-Profil verbunden: alte Einträge verwerfen
        if src.get(h, q["lb"]) != q["lb"]: db["feeds"].pop(h, None); lists.pop(h, None)
        src[h] = q["lb"]
    for h, q in P.items():
        if not q["lb"] or not re.fullmatch(r"[a-z0-9_]{2,30}", q["lb"]) or q["lb"].startswith("pk__"): continue
        try: root = ET.fromstring(get(f"https://letterboxd.com/{q['lb']}/rss/"))
        except Exception as e: errors[h] = str(e)[:80]; print("Ein Profil war nicht lesbar:", str(e)[:60].replace(q["lb"], "…"), "| Länge", len(q["lb"]), "| Kurzlink" if q["lb"] in db.get("short", {}).values() else ""); continue
        ok += 1
        rows = db["feeds"].setdefault(h, [])
        at = {(r[0], r[1], r[3]): i for i, r in enumerate(rows)}
        for i in root.iter("item"):
            t, desc, link = i.findtext(L + "filmTitle"), i.findtext("description") or "", i.findtext("link") or ""
            if t:
                sl = re.search(r"/film/([^/]+)/", link)
                r = [t[:120], int(i.findtext(L + "filmYear") or 0), float(i.findtext(L + "memberRating") or 0), i.findtext(L + "watchedDate") or "", i.findtext(T + "movieId") or "", text(desc), sl[1] if sl else "", ""]
                k = (r[0], r[1], r[3])
                if k in at: rows[at[k]] = r
                else: rows.append(r); new += 1
            elif "letterboxd-list" in (i.findtext("guid") or ""):
                f = [[html.unescape(b), a] for a, b in re.findall(r'<li>\s*<a href="https://letterboxd\.com/film/([^/"]+)/">([^<]*)</a>', desc)]
                more = re.search(r"plus (\d+) more", desc)
                e = {"t": (i.findtext("title") or "")[:80], "u": link, "n": len(f) + int(more[1] if more else 0), "f": f}
                l = lists.setdefault(h, []); j = next((j for j, x in enumerate(l) if x["u"] == link), None)
                if f and link.startswith("https://letterboxd.com/"): l.append(e) if j is None else l.__setitem__(j, e)
        time.sleep(2)
    ids = sorted({r[4] for v in db["feeds"].values() for r in v if r[4].isdigit() and not all((meta.get(r[4]) or ["", ""])[:2])})
    meta.update(wikidata(ids))
    db.update(at=int(time.time() * 1000), ok=ok, errors=errors)
    if enc:
        db["players"] = list(P.values()); RUNDE.write_text(enc(db), "utf-8")
        for f in [p, ROOT / "data/players.json", *(ROOT / "p").glob("*.json")]: f.unlink(missing_ok=True)  # nichts bleibt offen liegen
    else: p.write_text(json.dumps(db, ensure_ascii=False, separators=(",", ":")).replace('],["', '],\n["'), "utf-8")
    print(f"{ok} Profile geprüft, {new} neue Einträge, {len(errors)} Fehler")
    films_meta(db)
    if errors and not ok: sys.exit("Kein einziges Profil erreichbar")

def films_meta(db):
    p = ROOT / "data/meta.json"; old = json.loads(p.read_text("utf-8")) if p.exists() else {}
    films, tm = {}, {}
    for t, y in catalog(): films[norm(t) + str(y)] = (t, y)
    for v in db["feeds"].values():
        for r in v:
            k = norm(r[0]) + str(r[1]); films.setdefault(k, (r[0], r[1]))
            if r[4].isdigit(): tm[k] = r[4]
    for v in db["lists"].values():
        for l in v:
            for t, s in l["f"]:
                y = re.search(r"-((?:18|19|20)\d\d)$", s)
                if y: films.setdefault(norm(t) + y[1], (t, int(y[1])))
    week = int(time.time() // 604800)
    todo = {k: f for k, f in films.items() if k not in old or not old[k].get("w") and old[k].get("wk", 0) < week}
    if todo:
        m = meta_wikidata(todo, tm)
        for k in todo: old[k] = {**old.get(k, {}), **m.get(k, {"wk": week, "c": [], "g": [], "s": [], "p": []})}
        print(len(todo), "Filme bei Wikidata nachgeschlagen,", len(m), "gefunden")
    # Adresse der Filmseite bei Letterboxd (Wikidata P6127), je Film nur einmal
    ohne = [o for o in old.values() if o.get("w") and "l" not in o]
    for i in range(0, len(ohne), 300):
        S = {r["f"]: r["s"] for r in sparql("SELECT ?f ?s WHERE{VALUES ?f{" + " ".join("wd:" + o["w"] for o in ohne[i:i + 300]) + "} ?f wdt:P6127 ?s}")}
        if not S: break
        for o in ohne[i:i + 300]: s = S.get(o["w"], ""); o["l"] = s if re.fullmatch(r"[a-z0-9-]+", s) else ""
        time.sleep(1)
    p.write_text(json.dumps(old, ensure_ascii=False, separators=(",", ":")).replace('},"', '},\n"'), "utf-8")

if __name__ == "__main__": main()
