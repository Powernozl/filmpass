"""Sucht einmal am Tag, welche Filme gerade kostenlos in den öffentlich-rechtlichen Mediatheken laufen -> data/tv.json
Quelle: Filmliste von MediathekView (https://mediathekview.de), Nutzung dort mit Quellenangabe erlaubt.
Übernommen werden nur Titel, Sender, Datum, Länge und der Link zur offiziellen Seite. Keine Beschreibungen, Bilder oder Videodateien.
Ob und bis wann ein Film läuft, steht auf der offiziellen Seite (Enddatum für Suchmaschinen).
Land, Regie und Jahr kommen aus Wikidata (CC0). Läuft über .github/workflows/mediathek.yml."""
import concurrent.futures as cf, datetime as dt, json, lzma, os, re, sys, time, urllib.parse, urllib.request
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sync import OLD, ROOT, catalog, norm, sparql
UA = {"User-Agent": "Popcoernchen/1.0 (+https://github.com/Powernozl/filmpass)"}
MAX, MAX_ARTE = int(os.environ.get("MAX", 900)), int(os.environ.get("MAX_ARTE", 35))  # Seitenabrufe je Sender und Lauf
HEUTE = dt.datetime.now(dt.timezone.utc)
AUS, PRUEF = ROOT / "data/tv.json", ROOT / "data/tv-stand.json"

GEN = {"Q200092": "Horror", "Q157443": "Komödie", "Q859369": "Komödie", "Q860626": "Komödie", "Q471839": "Science-Fiction", "Q157394": "Fantasy", "Q959790": "Krimi", "Q1788980": "Krimi", "Q2484376": "Thriller", "Q590103": "Thriller", "Q1054574": "Liebe", "Q860626": "Liebe", "Q369747": "Krieg", "Q172980": "Western", "Q188473": "Action", "Q319221": "Abenteuer", "Q202866": "Animation", "Q93204": "Doku", "Q842256": "Musik", "Q17013749": "Historisch", "Q645928": "Historisch", "Q185867": "Noir", "Q130232": "Drama"}
def liste():
    """Filmliste Eintrag für Eintrag lesen (entpackt fast 500 MB, deshalb nicht am Stück)"""
    p = os.environ.get("FILMLISTE")
    if not p:
        p = "/tmp/filmliste.xz"
        with urllib.request.urlopen(urllib.request.Request("https://liste.mediathekview.de/Filmliste-akt.xz", headers=UA), timeout=300) as r, open(p, "wb") as f:
            while b := r.read(1 << 20): f.write(b)
    s = th = ""; rest = ""
    with lzma.open(p, "rt", encoding="utf-8") as f:
        while True:
            b = f.read(1 << 22); T = (rest + b).split('"X":'); rest = T.pop() if b else ""
            for t in T[0 if rest or not b else 0:]:
                t = t.strip().rstrip(",}").strip()
                if not t.startswith("[") or '"Filmliste"' in t[:20]: continue
                try: v = json.loads(t)
                except ValueError: continue
                if len(v) < 19: continue
                s, th = v[0] or s, v[1] or th; yield [s, th] + v[2:]
            if not b: break

LAND = dict(x.split(":") for x in """Deutschland:DE BRD:DE DDR:DE Bundesrepublik:DE Österreich:AT Schweiz:CH Frankreich:FR Italien:IT Spanien:ES Portugal:PT Großbritannien:GB England:GB UK:GB Irland:IE USA:US Kanada:CA Mexiko:MX Brasilien:BR Argentinien:AR Chile:CL Kolumbien:CO Peru:PE Bolivien:BO Uruguay:UY Paraguay:PY Venezuela:VE Ecuador:EC Kuba:CU Guatemala:GT Haiti:HT Schweden:SE Norwegen:NO Dänemark:DK Finnland:FI Island:IS Niederlande:NL Belgien:BE Luxemburg:LU Polen:PL Tschechien:CZ Tschechoslowakei:CZ CSSR:CZ ČSSR:CZ Slowakei:SK Ungarn:HU Rumänien:RO Bulgarien:BG Griechenland:GR Türkei:TR Zypern:CY Kroatien:HR Serbien:RS Jugoslawien:RS Slowenien:SI Montenegro:ME Nordmazedonien:MK Mazedonien:MK Albanien:AL Kosovo:XK Ukraine:UA Russland:RU Sowjetunion:RU UdSSR:RU Belarus:BY Litauen:LT Lettland:LV Estland:EE Georgien:GE Armenien:AM Aserbaidschan:AZ Kasachstan:KZ Kirgisistan:KG Usbekistan:UZ Tadschikistan:TJ Mongolei:MN Israel:IL Palästina:PS Libanon:LB Syrien:SY Jordanien:JO Irak:IQ Iran:IR Saudi-Arabien:SA Jemen:YE Katar:QA Ägypten:EG Tunesien:TN Algerien:DZ Marokko:MA Libyen:LY Sudan:SD Senegal:SN Mali:ML Niger:NE Nigeria:NG Ghana:GH Kamerun:CM Tschad:TD Äthiopien:ET Kenia:KE Uganda:UG Ruanda:RW Tansania:TZ Kongo:CD Angola:AO Mosambik:MZ Südafrika:ZA Namibia:NA Lesotho:LS Simbabwe:ZW Sambia:ZM Malawi:MW Madagaskar:MG Mauretanien:MR Somalia:SO Benin:BJ Togo:TG Elfenbeinküste:CI Guinea:GN Indien:IN Pakistan:PK Bangladesch:BD Nepal:NP Bhutan:BT Afghanistan:AF China:CN Hongkong:HK Taiwan:TW Japan:JP Südkorea:KR Korea:KR Nordkorea:KP Vietnam:VN Thailand:TH Kambodscha:KH Laos:LA Myanmar:MM Malaysia:MY Singapur:SG Indonesien:ID Philippinen:PH Australien:AU Neuseeland:NZ Malta:MT Moldau:MD Moldawien:MD""".split())
LA = "|".join(sorted(map(re.escape, LAND), key=len, reverse=True))
GATT = r"(?:Spiel|Fernseh|Dokumentar|Kinder|Animations|Kino|Zeichentrick|Märchen|Jugend|Stumm|TV-|Kriminal|Liebes)film|Fernsehkrimi|(?:Tragi|Krimi|Liebes|Familien)?[Kk]omödie|(?:\w+)?[Dd]rama|\w*[Tt]hriller|\w*[Kk]rimi|Western|Horror|Science-Fiction|Animation|Melodram\w*|Film|Doku\w*|Satire|Biopic|Literaturverfilmung|Roadmovie|Abenteuer\w*"
ANGABE = re.compile(rf"(?:({GATT})[^.\n]{{0,60}}?|\()\b((?:{LA})(?:\s*(?:/|,|und|-)\s*(?:{LA}))*)[,\s]*((?:19|20)\d\d)")
KINO = re.compile(r"^(Kino - (Filme|Stummfilme)|Kino|Spielfilme?|Filme?|Filme in der ARD|Filme im Ersten|Spielfilm-Highlights|Spielfilm in 3sat|Dokumentarfilm(zeit)?|Dokumentarfilm in 3sat|Schweizer Film|SommerKino im Ersten|DoX - Der Dokumentarfilm im BR|junger dokumentarfilm|NDR Dokfilm|DokFilm|Film im NDR|Film & Fiktion|Filme & Serien im BR|Familienfilme im WDR|Spielfilme für Familien|Kinder- und Familienfilme)$", re.I)
TV = re.compile(r"Fernsehfilm|FilmMittwoch|Herzkino|Endlich Freitag|Degeto|Sonntagsmärchen|Märchen", re.I)
WEG = re.compile(r"Audiodes|Hörfilm|Gebärden|Hörfassung|\(AD\)|[Kk]lare Sprache|Trailer|Making.of|\(\d+/\d+\)|S\d+[ /]*E\d+|\bFolge \d|\bTeil \d+( |$)|Podcast|Gespräch|Interview|Tatort|Polizeiruf|Traumschiff|Teaser|Vorschau|Preview", re.I)
SPR = re.compile(r"\s*[\(\[|-]+\s*(?:Originalversion[^)]*|Originalfassung[^)]*|OmU|OV|mit Untertiteln?|Englisch|Französisch|Spanisch|Italienisch|Originalton[^)]*|UT|HD|Director.s Cut|Langfassung|FSK ?\d+)\s*[\)\]]?\s*$", re.I)
NAMEN = {"ARTE.DE": "Arte", "3Sat": "3sat", "ARD": "ARD", "ZDF": "ZDF", "ZDFneo": "ZDF", "ZDFinfo": "ZDF", "ZDF-tivi": "ZDF", "KiKA": "KiKA", "SRF": "SRF", "ORF": "ORF", "DW": "DW"}
AUSLAND = {"ARTE.FR", "ARTE.ES", "ARTE.PL", "ARTE.EN", "ARTE.IT", "Funk.net", "PHOENIX", "tagesschau24", "SRF"}

# Originalfassungen stehen in der Filmliste als eigener Eintrag, oft mit derselben Adresse: {Adresse: "ov" oder "omu"}
ORIG = re.compile(r"[\(\[|-]\s*(?:Original(?:version|fassung|ton)|OmU\b|OV\b)", re.I); OVU = {}
def ton(o):
    """ov/omu: auch im Original, de: ausländischer Film nur auf Deutsch, leer: unbekannt. Nur bei der ARD ist die Liste vollständig genug für „de“."""
    return OVU.get(o["u"]) or ("de" if o["s"] == "ARD" and (o["cc"] or [""])[0] not in ("", "DE", "AT", "CH") else "")

def kandidaten():
    K, Z = {}, defaultdict(list)
    for r in liste():
        if r[0] not in AUSLAND and ORIG.search(r[2]) and not re.search("Audiodes", r[2]): OVU[re.sub("^http:", "https:", r[9])] = "omu" if re.search(r"OmU|Untertitel", r[2]) else "ov"
        s, th, ti = r[0], r[1], r[2].strip()
        if s in AUSLAND or r[5].count(":") != 2: continue
        h, m, q = map(int, r[5].split(":")); mi = h * 60 + m + (q > 29)
        if not 52 <= mi <= 330 or WEG.search(ti) or not r[9].startswith("http"): continue
        if r[18] and "DE" not in r[18]: continue
        try: t0 = int(r[16])
        except ValueError: continue
        if t0 > HEUTE.timestamp(): continue
        a = ANGABE.search(ti) or ANGABE.search(r[7][:400]); kino, tv = bool(KINO.match(th)), bool(TV.search(th))
        if not (kino or tv or (a and re.match(r"Spielfilm|Dokumentarfilm|Kinofilm", a[1] or ""))): continue
        ti = re.sub(rf"\s*[-–|,(]\s*(?:{GATT})\b.*$", "", ti) if ANGABE.search(ti) or re.search(r" - (Spielfilm|Dokumentarfilm|Fernsehfilm)", ti) else ti
        for _ in range(3): ti = SPR.sub("", ti).strip()
        ti = re.sub(r"^(Spielfilm|Dokumentarfilm|Filmmittwoch|Film|Kino)\s*:\s*", "", ti, flags=re.I).strip(" -–|")
        if len(ti) < 2: continue
        cc = [LAND[x] for x in re.findall(LA, a[2])] if a else []
        o = {"t": ti, "y": int(a[3]) if a else 0, "cc": cc[:1], "alle": cc, "s": NAMEN.get(s, "ARD"), "u": re.sub("^http:", "https:", r[9]), "d": dt.date.fromtimestamp(t0).isoformat(), "m": mi, "art": "tv" if tv or (a and (a[1] or "").startswith("Fernseh")) else "doku" if re.search(r"dok", th + (a[1] or "" if a else ""), re.I) else "kino", "txt": r[7][:600], "ov": bool(re.search(r"Original|OmU|\bOV\b", r[2]))}
        k = norm(ti); alt = K.get(k); Z[k].append(o)
        # Dieselbe Fassung mehrfach: deutsche Fassung vor Original, neuere vor älterer
        if not alt or (alt["ov"], -int(alt["d"].replace("-", ""))) > (o["ov"], -int(o["d"].replace("-", ""))):
            if alt: o["y"], o["cc"], o["alle"] = o["y"] or alt["y"], o["cc"] or alt["cc"], o["alle"] or alt["alle"]
            K[k] = o
        elif not alt["y"]: alt["y"], alt["cc"], alt["alle"] = o["y"], o["cc"], o["alle"]
    # Hat nur ein anderer Sender die Originalfassung, kommt dessen Eintrag zusätzlich mit. Welcher bleibt, entscheidet main().
    L = list(K.values())
    for k, o in K.items():
        if o["u"] in OVU: continue
        z = max((x for x in Z[k] if x["u"] in OVU and abs(x["m"] - o["m"]) < 9), key=lambda x: x["d"], default=None)
        if z: L.append({**z, "y": z["y"] or o["y"], "cc": z["cc"] or o["cc"], "alle": z["alle"] or o["alle"]})
    return L

def teile(t):
    """Mögliche Schreibweisen: ganzer Titel, ohne Untertitel, nur Untertitel"""
    P = [t] + [x for x in re.split(r"\s+[-–|]\s+|:\s+", t) if len(x) > 3]
    return list(dict.fromkeys(P))[:3]
def dicht(a, m): return a and 0.92 <= m / a <= 1.05
def nenne(names, txt): return any(len(n.split()[-1]) > 3 and re.search(r"\b" + re.escape(n.split()[-1]) + r"\b", txt) for n in re.split(r", ?| & |/", names) if n.strip())

def erkennen(K):
    """Titel mit Wikidata abgleichen: Jahr, Länge, Land oder Regie muss passen, ein gleicher Titel allein reicht nicht."""
    tr = defaultdict(dict); L = sorted({p for o in K for p in teile(o["t"])})
    for i in range(0, len(L), 60):
        v = " ".join(json.dumps(x, ensure_ascii=False) + "@" + l for x in L[i:i + 60] for l in ("de", "en", "fr", "mul", "it", "es"))
        for r in sparql("SELECT DISTINCT ?l ?f WHERE{VALUES ?l{" + v + "} {?f rdfs:label ?l} UNION {?f skos:altLabel ?l} ?f wdt:P31/wdt:P279* wd:Q11424}"): tr[norm(r["l"])][r["f"]] = 1
        time.sleep(.4)
    ids = sorted({f for x in tr.values() for f in x}); F = {f: {"y": set(), "c": {}, "own": set(), "d": {}, "m": set(), "l": "", "de": "", "s": "", "g": set(), "n": 0} for f in ids}
    for i in range(0, len(ids), 80):
        v = "VALUES ?f{" + " ".join("wd:" + f for f in ids[i:i + 80]) + "}"
        for r in sparql("SELECT ?f ?y ?m ?s ?en ?de ?mu ?n WHERE{" + v + " ?f wikibase:sitelinks ?n. OPTIONAL{?f wdt:P577 ?p. BIND(YEAR(?p) AS ?y)} OPTIONAL{?f wdt:P2047 ?m} OPTIONAL{?f wdt:P6127 ?s} OPTIONAL{?f rdfs:label ?en. FILTER(LANG(?en)='en')} OPTIONAL{?f rdfs:label ?de. FILTER(LANG(?de)='de')} OPTIONAL{?f rdfs:label ?mu. FILTER(LANG(?mu)='mul')}}"):
            f = F[r["f"]]; f["n"] = int(r["n"])
            if r.get("y", "").lstrip("-").isdigit(): f["y"].add(int(r["y"]))
            try: f["m"].add(float(r["m"]))
            except (KeyError, ValueError): pass
            f["s"] = r.get("s", f["s"]); f["l"] = r.get("en") or r.get("mu") or f["l"] or r.get("de", ""); f["de"] = r.get("de") or r.get("mu") or ""
        for r in sparql("SELECT ?f ?c ?iso ?d ?dl ?g ?na ?ge WHERE{" + v + " {?f wdt:P495 ?c. OPTIONAL{?c wdt:P297 ?iso}} UNION {?f wdt:P57 ?d. ?d rdfs:label ?dl. FILTER(LANG(?dl) IN('en','mul')) OPTIONAL{?d wdt:P21 ?g} OPTIONAL{?d wdt:P27 ?na}} UNION {?f wdt:P136 ?ge} UNION {?f wdt:P31 wd:Q506240. BIND(wd:Q506240 AS ?ge)}}"):
            f = F[r["f"]]
            if "c" in r: f["c"][r["c"]] = OLD.get(r["c"]) or r.get("iso", "")
            if "d" in r: f["d"][r["d"]] = (r["dl"], r.get("g", ""))
            if "na" in r: f["own"].add(r["na"])
            if "ge" in r: f["g"].add(r["ge"])
        time.sleep(.4)
    for o in K:
        best = None
        for p in teile(o["t"]):
            for f in tr.get(norm(p), {}):
                w = F[f]; ys, ccs = w["y"], set(w["c"].values()) - {""}; di = ", ".join(n for n, _ in w["d"].values())
                jahr = o["y"] and any(abs(a - o["y"]) <= 1 for a in ys)
                if o["y"] and ys and not any(abs(a - o["y"]) <= 2 for a in ys): continue
                land = bool(ccs & set(o["alle"])); lang = any(dicht(a, o["m"]) for a in w["m"]); reg = nenne(di, o["txt"]) if di else False
                if w["m"] and not any(0.8 <= o["m"] / a <= 1.2 for a in w["m"] if a) and not (jahr and land): continue
                q = 3 * bool(jahr) + 2 * lang + 2 * reg + land + (p == o["t"]) + min(w["n"], 30) / 40
                if (jahr and (land or lang or reg or not o["alle"])) or (reg and (lang or p == o["t"])) or (lang and p == o["t"] and not o["y"] and len([1 for z in tr[norm(p)] if any(dicht(a, o["m"]) for a in F[z]["m"])]) == 1):
                    if not best or q > best[0]: best = (q, f)
        if best:
            w = F[best[1]]; c = {a: b for a, b in w["c"].items() if re.fullmatch("[A-Z]{2}", b)}; own = sorted(b for a, b in c.items() if a in w["own"])
            G = {g for _, g in w["d"].values()}; W, M = {"Q6581072", "Q1052281"}, {"Q6581097"}
            o.update(w=best[1], de=w["de"] or o["t"], t=w["l"] or o["t"], y=min(w["y"]) if w["y"] else o["y"], cc=[own[0] if own else o["cc"][0] if o["cc"] and o["cc"][0] in c.values() else (sorted(c.values()) or o["cc"] or [""])[0]],
                     dir=", ".join(n for n, _ in w["d"].values())[:90], g="" if not G or "" in G else "w" if G <= W else "m" if G <= M else "n" if not G & (W | M) else "g", l=w["s"], n=w["n"])
            if o["art"] == "kino" and "Q93204" in w["g"]: o["art"] = "doku"
            if "Q506240" in w["g"]: o["art"] = "tv"
            o["ge"] = list(dict.fromkeys(GEN[g] for g in GEN if g in w["g"]))[:4]
            o["x"] = "".join(a for a, b in (("s", "Q15180" in w["c"]), ("q", w["g"] & {"Q20442589", "Q85133165"}), ("h", w["g"] & {"Q200092", "Q853630", "Q1342372"}), ("a", w["g"] & {"Q20650540", "Q1107"}), ("d", w["g"] & {"Q93204"})) if b)
        elif o["art"] == "kino" and o["s"] in ("ARD", "ZDF") and (not o["cc"] or o["cc"][0] in ("DE", "AT")): o["art"] = "tv"  # Kinofilme kennt Wikidata fast immer
    return K

MON = {m: i + 1 for i, m in enumerate("Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split())}
def bis(h):
    """Enddatum aus der offiziellen Seite, so wie es die Sender selbst angeben"""
    if m := re.search(r'property="expires" content="(\d{4}-\d\d-\d\d)|"expires":"(\d{4}-\d\d-\d\d)|Verfügbar bis <time dateTime="(\d{4}-\d\d-\d\d)', h): return next(x for x in m.groups() if x)
    if m := re.search(r"Verfügbar bis:?\s*</dt>\s*<dd[^>]*>\D{0,40}?(\d\d)\.(\d\d)\.(\d{4})", h): return f"{m[3]}-{m[2]}-{m[1]}"
    if (m := re.search(r"Verfügbar bis zum (\d+)\. (\w+) (\d{4})", h)) and m[2] in MON: return f"{m[3]}-{MON[m[2]]:02}-{int(m[1]):02}"
    return ""

def pruefen(K):
    """Läuft der Film noch, und bis wann? Dazu wird die offizielle Seite gelesen, je Sender nacheinander.
    Arte wünscht 42 Sekunden Abstand, deshalb dort nur ein paar Seiten je Lauf, der Rest über die Sitemap.
    Stand je Seite: [läuft, geprüft am, läuft bis]"""
    st = json.loads(PRUEF.read_text()) if PRUEF.exists() else {}; tag = HEUTE.date(); neu = {}; T = tag.isoformat()
    try: arte = set(re.findall(r"/de/videos/(\d{6}-\d{3}-[A-F])", urllib.request.urlopen(urllib.request.Request("https://www.arte.tv/static/opa_static/sitemap/de_programs.xml", headers=UA), timeout=120).read().decode()))
    except Exception as e: print("Arte-Sitemap:", e); arte = None
    def ruf(u):
        u = urllib.parse.quote(u, safe=":/?&=%#+,;@~!$'()*")
        for n in range(2):
            try: return 200, urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read().decode("utf-8", "ignore")
            except Exception as e:
                c = getattr(e, "code", 0)
                if c in (404, 410): return c, ""
                time.sleep(3)
        return 0, ""
    H = defaultdict(list)
    for o in K:
        u, a = o["u"], st.get(o["u"]); o["bis"] = ""
        if "arte.tv" in u:
            m = re.search(r"(\d{6}-\d{3}-[A-F])", u)
            if arte is not None and not (m and m[1] in arte): o["ok"] = False; continue
        if a:
            neu[u] = a; o["bis"] = a[2]; o["ok"] = bool(a[0]) and (not a[2] or a[2] >= T)
            alter = (tag - dt.date.fromisoformat(a[1])).days
            # Mit bekanntem Enddatum selten neu prüfen, kurz nach Ablauf noch einmal (Verlängerung)
            if alter < 7 + sum(map(ord, u)) % 5 and not (a[0] and a[2] and a[2] < T): continue
        else: o["ok"] = "arte.tv" in u and o["d"] >= (tag - dt.timedelta(90)).isoformat()
        H[urllib.parse.urlsplit(u).netloc].append(o)
    print("Seiten zu prüfen:", {k: len(v) for k, v in H.items()})
    def seite(x):
        w, L = x; ar = "arte.tv" in w; L.sort(key=lambda o: o["d"], reverse=True); L.sort(key=lambda o: o["u"] in st)
        for o in L[:MAX_ARTE if ar else MAX]:
            c, h = ruf(o["u"]); e = bis(h) if c == 200 else ""
            if c == 0: time.sleep(5); continue  # nicht erreichbar: alter Stand gilt weiter
            # ZDF, 3sat und Arte nennen immer ein Enddatum, wenn das Video da ist
            o["ok"] = c == 200 and (e >= T if e else not re.search(r"zdf\.de|3sat\.de|arte\.tv", w)); o["bis"] = e; neu[o["u"]] = [int(o["ok"]), T, e]; time.sleep(42 if ar else .3)
    with cf.ThreadPoolExecutor(8) as p: list(p.map(seite, H.items()))
    PRUEF.write_text(json.dumps(dict(sorted(neu.items())), separators=(",", ":")))
    return [o for o in K if o["ok"]]

def main():
    K = kandidaten(); print("Kandidaten:", len(K)); K = pruefen(K); print("Noch da:", len(K))
    if len(K) < 50: sys.exit("Zu wenige Filme, alter Stand bleibt.")
    K = erkennen(K); alt = {}
    if AUS.exists():
        for f in json.loads(AUS.read_text("utf-8"))["f"]: alt[f[6]] = f[8]
    out, da = [], set()
    for o in sorted(sorted(K, key=lambda o: o["d"], reverse=True), key=lambda o: o["u"] not in OVU):
        k = o.get("w") or norm(o["t"])
        if k in da: continue
        da.add(k); de = o.get("de", "")
        # seit wann in dieser Liste: für „Neu dabei“
        out.append([o["t"], o["y"], (o["cc"] or [""])[0], o.get("dir", ""), o.get("g", ""), o.get("x", ""), o["u"], o["s"], alt.get(o["u"]) or (HEUTE.date().isoformat() if alt else o["d"]), o["m"], o["art"], de if norm(de) != norm(o["t"]) else "", o.get("l", ""), o.get("n", 0), "/".join(o.get("ge", [])), o["bis"], ton(o)])
    out.sort(key=lambda f: f[8], reverse=True)
    erk = sum(1 for o in K if o.get("w")); print("Erkannt:", erk, "von", len(K), "| Länder:", len({f[2] for f in out if f[2]}))
    AUS.write_text(json.dumps({"at": HEUTE.isoformat(timespec="minutes"), "f": out}, ensure_ascii=False, separators=(",", ":")), "utf-8")
if __name__ == "__main__": main()
