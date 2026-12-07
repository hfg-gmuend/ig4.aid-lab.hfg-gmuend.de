# IG4 · Ressourcen zur Workflow-Werkstatt

Statische Ressourcenseite für Interaktionsgestaltung im vierten Semester an der HfG Schwäbisch Gmünd.

- Live: https://ig4.aid-lab.hfg-gmuend.de/
- [Arbeitsauftrag für die D-Sitzung](Briefing.md) · [Kontext für Agenten](KONTEXT.md)
- [Lokale Vorschau](docs/index.html), direkt im Browser öffnen
- [Quellensammlung](data/Quellen.md) und [strukturierter Ressourcenindex](data/Ressourcenindex.json)

## Aufbau der Seite

Die Seite hat zwei Ansichten mit Pill-Tabs oben: **Katalog** (Start, Adresse `#katalog`) und **Einstiege** (`#einstiege`, die drei Stationen A, B, C mit einem Wegweiser oben). Die Suche schwebt oben. Daneben öffnet ein Filterknopf (oder ein Klick ins leere Suchfeld) ein Feld mit Herkunft und häufigen Begriffen. Eine Leiste mit Schnellzugriff schwebt unten. Tabs, Suche und Leiste sind einheitlich pillenförmig. Im Kopf steht das Logo des AI+D Lab. Sprünge innerhalb der Seite scrollen weich und landen auf derselben Linie. Ohne JavaScript stehen beide Ansichten untereinander.

Für das Ende der Stunde: `docs/index.html#einstiege` öffnet die Einstiege mit Tabs und allen drei Wegen im Bild, auch bei 1280 × 720.

## Bauen und prüfen

Alle Werkzeuge nutzen die Python-Standardbibliothek. Es gibt keine npm- oder pip-Abhängigkeiten. `medien-holen.py` braucht das macOS-Werkzeug `sips` und Netzzugang. Logos kommen zuerst von [svgl.app](https://svgl.app/docs/api), sonst als Favicon der Originalseite, sonst erscheint ein Platzhalter.

```sh
python3 tools/index-abgleichen.py              # Vorschau: Zeilenangaben im Index nach Änderungen an Quellen.md
python3 tools/index-abgleichen.py --schreiben  # übernehmen
python3 tools/medien-holen.py                  # fehlende Logos holen (--svgl: Favicons durch svgl-Logos ersetzen, --neu: alle, --vorschau: Vorschaubilder)
python3 tools/medien-holen.py --farben         # ohne Netz: Darstellung der Favicons im Kreis neu bestimmen
python3 tools/website-bauen.py                 # docs/index.html neu erzeugen
python3 tools/website-pruefen.py               # Abnahmeprüfung, Exit-Code 1 bei Fehlern
```

| Datei | Aufgabe |
|---|---|
| `data/Quellen.md` | Redaktionelle Basis. **Einstiege nach Aufgabe** und **Katalog** werden ausgegeben. Die historische Kurzliste und die HfG-Rubrik stehen als nicht ausgegebene Abschnitte darin. |
| `data/Ressourcenindex.json` | Plattform, Belegstellen und Rollen je kanonischer URL. |
| `data/medien.json` | Zuordnung von Logos (svgl oder Favicon) und Vorschaubildern, mit Quelle, sha256 und der Darstellung im Kreis: Art (Fläche, Markenfarbe, Tinte, Weiß, Dunkel), Skala und Versatz für gleich große Glyphen. |
| `tools/quellenbasis.py` | Gemeinsames Parsen und URL-Normalform. |
| `tools/vorlage.html` | Seitengerüst mit Platzhaltern, Icons als `@ICON:name@`. |
| `tools/icons/` | Lucide-SVGs (lucide-static 1.78.0) mit Herkunft und Prüfsummen in `QUELLEN.txt`. |
| `tools/marken/` | Logo des AI+D Lab für den Kopf, mit Herkunft und Prüfsumme in `QUELLEN.txt`. |
| `docs/style.css`, `docs/katalog.js` | Gestaltung sowie Ansichten, Suche, Filter, Leiste und Seitenindex. |
| `docs/medien/` | Favicons und Vorschaubilder, lokal abgelegt. Zur Laufzeit gibt es keine Anfragen an Dritte. |
| `docs/fonts/`, `docs/lizenzen/` | Inter (OFL) und die Lizenztexte für Schrift und Icons. |
| `tools/website-pruefen.py` | Abnahme: Sprungmarken, Katalog und Index, dazu der genaue Dateibestand von `docs/`. Jede Mediendatei muss mit Prüfsumme in `data/medien.json` stehen und benutzt werden, jede Lizenzdatei verlinkt und gleich ihrer Quelle sein. |

## Redaktionelle Regeln

- Eine Quelle steht einmal im Katalog. Originalbeiträge und Dokumentation desselben Projekts stehen als Begleitlinks in derselben Zeile.
- Live-Kerne und Vertiefungen in den Einstiegen nutzen Ziel-URLs aus dem Katalog. Der Builder bricht ab, wenn eine fehlt.
- Zeilen mit der Rolle „Voraussetzung“ erscheinen je Station als leise Zeile „Du brauchst“ mit kleinem Logo. Ihre Ziele müssen nicht im Katalog stehen, brauchen aber einen Indexeintrag.
- Logos nach Augenmaß korrigieren: In `data/medien.json` beim Host ein Feld `anpassung` setzen (etwa `{"art": "weiss", "skala": 60, "warum": "…"}`), dann `medien-holen.py --farben`.
- Jeder neue Link braucht einen Indexeintrag. Danach `index-abgleichen.py --schreiben`, damit Abschnitt und Zeile der Belegstellen stimmen. Für neue Hosts `medien-holen.py` ausführen, sonst erscheint ein Platzhalter.
- Absätze nach einer Katalogtabelle bleiben redaktionelle Vermerke und erscheinen nicht auf der Seite.

## Design-Review

```sh
python3 tools/review-bauen.py   # entwurf/ausgabe/: Review-Seite mit Website, Feedback-Panel und dem Feedback der Vorrunde
```

Die Review-Seite läuft als privates Artefakt auf claude.ai und speichert das Feedback in dessen Datenbank (Runde 1: `bauteile`, `markierungen`; ab Runde 2: `rundeN-bauteile`, `rundeN-markierungen`, aktuell Runde 4). Das Feedback der Vorrunden liegt zusätzlich unter `.intern/feedback-runde-N/`, `tools/review-bauen.py` liest die Vorrunde aus `VORRUNDE_NR`. `entwurf/ausgabe/` ist ignoriert.

## Anleihen beim Gamedesign-Katalog

Vorbild war [hfg-gmuend/gamedesign.aid-lab.hfg-gmuend.de](https://github.com/hfg-gmuend/gamedesign.aid-lab.hfg-gmuend.de) (SvelteKit, pnpm). Übernommen wurden Muster, kein Stack: selbst gehostete Schriften, Lucide-Icons als einzelne SVGs, lokal abgelegte Favicons, Fußzeile mit AID-Lab, HfG, Impressum und Datenschutz sowie eine Prüfung der Daten vor der Veröffentlichung. Ein Wechsel auf SvelteKit und `@lucide/svelte` wäre eine Umfangsänderung mit npm-Abhängigkeiten und ist mit Ron abzustimmen. Die Gestaltung lehnt sich an [alasdairmonk.com](https://www.alasdairmonk.com/) an.

## Veröffentlichung

Vorgesehenes GitHub-Repository ist `hfg-gmuend/ig4.aid-lab.hfg-gmuend.de`. Der Ordner `docs/` ist die Pages-Quelle (`main`, `/docs`, `.nojekyll`, nur relative Pfade). `docs/CNAME` enthält die Adresse `ig4.aid-lab.hfg-gmuend.de`, gleich dem Repository-Namen wie bei gamedesign. Publishing-Quelle, Repository-Sichtbarkeit, Domain und Freigabe entscheidet Ron separat. [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
