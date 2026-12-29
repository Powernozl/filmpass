# Popcörnchen

Filme sammeln, Challenges und Duelle mit Freund:innen. App: https://powernozl.github.io/filmpass/

- `index.html`, `app.js`: die App
- `data.js`: Filmkatalog, 100er-Listen, Gratis-Links und Karte
- `net.js`: Datenquellen (GitHub, Firebase, Wikidata)
- `data/players.json`: fest eingetragene Mitspielende
- `data/feeds.json`: Letterboxd-Einträge, wird automatisch geschrieben
- `motive.js`: Symbole für die Plakate, Zuordnung in `katalog/motive.txt`
- `tools/sync.py` und `.github/workflows/sync.yml`: Abgleich alle drei Stunden über die öffentlichen RSS-Feeds
- `tools/firestore-filmpass.rules`: Firebase-Regeln für Mitspielende und Duelle
- `p/`: einmalig importierte alte Filme
- `katalog/themen.txt`, `katalog/listen.txt`, `katalog/eigene.txt`: Themenfilme und Listen zum Ergänzen, danach `python3 tools/katalog.py` ausführen
- `data/meta.json`: Cast, Genres, Studios (Wikidata)

> **TMDB is not used.** No TMDB API, data or images. **TMDB wird nicht genutzt.** Details: [TMDB.md](TMDB.md)

## Nur mit Einladung

Ist das Secret `EINLADUNG` gesetzt, liegen Namen, Filme und Duelle nur noch verschlüsselt in `data/runde.txt` und in Firebase (`fp_x`). Lesbar sind sie nur mit dem Einladungscode. Einrichten: App öffnen mit `#einrichten` am Ende des Links.

## Filmabend

Gemeinsam einen Film finden: „Rauswählen“ (alle schlagen 1 bis 3 Filme vor, reihum fliegt einer raus, dann wird abgestimmt), „Wischen“ und „Drei für euch“. Die Handys gleichen sich über einzelne, nummerierte Züge ab, die wie alles andere mit dem Einladungscode verschlüsselt sind. Eine Watchlist sieht die Runde nur, wenn jemand sie selbst teilt.

## Laufzeiten, Lieblingsleute und Design

Laufzeiten (`data/min.json`, erzeugt mit `tools/minuten.py`), die Kategorien für „Kenn ich“ (`data/kennen.json`, `tools/kennen.py`) und Filmografien der Lieblingsleute kommen aus Wikidata (CC0). „Kenn ich“, „Weitergucken“, Lieblingsfigur und Zitat bleiben auf dem Gerät. Das Design „Memento mori“ ist eine eigene Zeichnung nach alten Vanitas-Motiven und enthält kein Material aus Filmen. Schrift: Grenze Gotisch (SIL Open Font License, `fonts/LICENSE-GrenzeGotisch.txt`).

## Eigene Geräte abgleichen

„Geräte verbinden“ im Profil erzeugt einen Code. Damit gleichen sich zum Beispiel Handy und Tablet derselben Person ab. Übertragen werden nur Änderungen, verschlüsselt (AES-GCM) mit einem Schlüssel aus diesem Code, den die Runde nicht kennt. Die Einträge liegen in `fp_x` mit Kennungen ab `zzzz` und werden beim normalen Laden übersprungen.

## Zweck und Nutzung

Popcörnchen ist ein privates Hobbyprojekt, **nur für den persönlichen, nicht kommerziellen Gebrauch und zum Spaß**. Keine Werbung, keine Einnahmen, kein Verkauf. Eine kommerzielle Nutzung ist nicht vorgesehen und nicht erlaubt.

*This is a private, non-commercial hobby project for personal use only. No ads, no revenue. Commercial use is not permitted.*

## Quellen und Rechte

- Filmdaten: Wikidata (CC0). Auszüge aus Wikipedia werden live geladen (CC BY-SA 4.0).
- Plakate gestaltet die App selbst, es werden keine echten Filmplakate gezeigt oder gespeichert. Symbole: [game-icons.net](https://game-icons.net) (Lorc, Delapouite und andere, CC BY 3.0), verkleinert und umgefärbt. Schrift: Anton (SIL Open Font License). Die Plakate der Dune-Filme und die Dünenlandschaft im Dune-Design sind eigens gezeichnet (`tools/plakate.py`), ohne Vorlagen aus echten Plakaten, ohne Figuren und Logos. Die Schrift dieses Designs ist Michroma (SIL Open Font License).
- Gratis-Links nur zu Kanälen der Rechteinhaber und zu öffentlichen Einrichtungen.
- Mediatheken: Filmliste von MediathekView (Quelle genannt, einmal täglich geladen über `tools/mediathek.py`). Übernommen werden Titel, Sender, Datum, Länge und Link, keine Beschreibungen, Bilder oder Videos.
- `data/frei.json`: frei nutzbare Langfilme bei Wikimedia Commons (`tools/frei.py`). Nur Filme, bei denen Regie, Drehbuch und Musik seit über 70 Jahren tot sind.
- JustWatch und filmfriend werden nur verlinkt. Filmfriend-Kennungen kommen aus Wikidata, Eigenproduktionen von Netflix, Prime Video und Co. aus Wikipedia-Kategorien und Wikidata (`tools/dienste.py`). Die Seiten der Dienste werden nicht ausgelesen.
- Nicht verlinkt: Archive ohne Rechte an den Filmen.
- Es werden nur RSS-Feeds von Personen gelesen, die sich selbst angemeldet haben.
- JSZip: MIT-Lizenz, siehe `lib/`.
- Schriften: Dela Gothic One und Instrument Sans, SIL Open Font License, siehe `fonts/`.
- Kein Angebot von Letterboxd und nicht mit Letterboxd verbunden.
- Löschwünsche und Hinweise: [Issues](https://github.com/Powernozl/filmpass/issues)
