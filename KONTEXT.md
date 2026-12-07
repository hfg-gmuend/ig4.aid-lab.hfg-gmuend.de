# Kontext für Agenten · IG4-Ressourcenwebsite

Stand 7. Dezember 2026. Diese Datei hält fest, was eine neue Sitzung wissen muss, um an der Seite weiterzuarbeiten. Regeln und Freigaben stehen in [AGENTS.md](AGENTS.md), Befehle in [README.md](README.md). Auf Rons Rechner ergänzt `.intern/Kontext.md` die privaten Teile: Feedbackrunden, Review-Artefakt und offene Entscheidungen.

## Veröffentlichung

- Live unter https://ig4.aid-lab.hfg-gmuend.de/, Repository https://github.com/hfg-gmuend/ig4.aid-lab.hfg-gmuend.de (öffentlich).
- GitHub Pages veröffentlicht `main` aus `/docs` ohne Build. Jeder Push auf `main` geht in etwa 30 Sekunden live.
- `docs/CNAME` enthält die Adresse; Repository-Name und Adresse sind gleich, wie bei gamedesign.aid-lab.hfg-gmuend.de. HTTPS ist erzwungen, die DNS der Subdomain zeigt auf `hfg-gmuend.github.io`.
- Gearbeitet wird auf `ig4/d-ressourcenwebsite`. `main` wird per Fast-Forward nachgezogen.
- Push, Pages und Domain nur mit Rons ausdrücklicher Freigabe in der jeweiligen Sitzung.

## Ablauf einer Änderung

1. `data/Quellen.md` bearbeiten (redaktionelle Basis). Jeder neue Link braucht einen Eintrag in `data/Ressourcenindex.json`. Danach `python3 tools/index-abgleichen.py --schreiben`.
2. Neue Hosts: `python3 tools/medien-holen.py` holt das Logo.
3. `python3 tools/website-bauen.py`, dann `python3 tools/website-pruefen.py`. Die letzte Zeile muss „Ergebnis: bestanden“ lauten. Der Neubau ist deterministisch: zweimal bauen ergibt dieselbe Datei.
4. Sichtprüfung bei 390, 768, 1440 und 1600 px in Hell und Dunkel, dazu 1280 × 720 für den Beamer, per Tastatur und ohne JavaScript.

## Datenmodell in `data/Quellen.md`

- **Einstiege nach Aufgabe:** je Station (A, B, C) eine Tabelle mit den Rollen `Live-Kern`, `Vertiefung` und `Voraussetzung`.
  - Live-Kerne und Vertiefungen müssen dieselbe Ziel-URL wie ein Katalogeintrag haben, sonst bricht der Builder ab.
  - Voraussetzungen erscheinen als leise Zeile „Du brauchst“ unter der Einleitung der Station und dürfen außerhalb des Katalogs liegen.
- **Katalog:** fünf Bereiche. Eine kanonische URL steht genau einmal. Begleitlinks eines Projekts stehen in derselben Zeile.
- **Nicht ausgegeben:** Absätze nach einer Katalogtabelle sind redaktionelle Vermerke. Die historische Kurzliste und die HfG-Rubrik bleiben als Beleg in der Datei, erscheinen aber nicht auf der Seite.
- **Katalognotizen** beschreiben die Quelle selbst, belegt aus Herstellerseite, README oder Paket-Metadaten. Recherchevermutungen gehören in einen Vermerk, nicht in die Notiz. Kosten, Konten und Grenzen stehen dabei, soweit belegt.

## Logos (`tools/medien-holen.py`, `data/medien.json`)

- **Reihenfolge je Host:** zuerst ein SVG von [svgl.app](https://svgl.app/docs/api), zugeordnet über die Marken-URL (Startseite des Hosts, `docs.`/`developers.` zählen zur Marke). Sonst das Favicon der Originalseite, sonst ein Platzhalter. Alles liegt lokal in `docs/medien/`, die Seite lädt nichts von Dritten.
- **Darstellung im Kreis**, gemessen per `sips`-Rendering und Pixelanalyse:
  - `flaeche`: eigene Farbe als Kreis
  - `akzent`: einfarbige farbige Glyphe auf der Markenfarbe, weiße Glyphe ab 3:1, sonst schwarze ab 7:1
  - `tinte`: schwarz-graue Glyphe, folgt dem Farbmodus
  - `weiss`: mehrfarbige Glyphe oder ganze App-Kachel auf Weiß
  - `dunkel`: helle Glyphe auf `#171717`
- **Größe:** `skala` und `versatz` setzen jede Glyphe auf gleiche Größe (52 % des Kreises) und in die Mitte.
- **Anpassung nach Augenmaß:** Das Feld `anpassung` je Host in `data/medien.json` überschreibt die Messung, mit Begründung in `warum`. Derzeit betrifft das doi, Berkeley, Reddit, Instagram und YouTube.
- **Rand:** Nur helle und neutrale Kreise bekommen einen feinen Rand (`mit-rand`). Farbige Kreise bleiben randlos.
- **Prüfung:** `website-pruefen.py` gleicht `docs/` genau ab. Jede Mediendatei steht mit sha256 und Größe in `data/medien.json` und wird benutzt. Lizenzdateien gleichen ihrer Quelle, Schriften und Lucide-Icons ihrer `QUELLEN.txt`. Dazu kommen Kontraste, Skala und `CNAME`.

## Gestaltung (von Ron in fünf Review-Runden entschieden)

- **Vorbild und Farbe:**
  - Vorbild ist alasdairmonk.com: schmale Spalte links der Mitte, ruhige Listenzeilen mit rundem Logo, feine Linien, weiche Hover-Flächen.
  - Grautöne nach Tailwind „neutral“, grüner Statuspunkt.
  - Stationsfarben: A Blau `#3b82f6`, B Bernstein `#d97706`, C Violett `#8b5cf6`.
  - Normale Groß- und Kleinschreibung, Schrift Inter.
- **Aufbau:**
  - Zwei Ansichten mit Pill-Tabs, Start im Katalog. `#einstiege` zeigt Tabs und den Wegweiser mit allen drei Stationen auch bei 1280 × 720 (Fensterwechsel am Ende der Stunde).
  - Bedienleisten durchgehend pillenförmig: Tabs, schwebende Suche mit rundem Filterknopf, schwebende Leiste unten. Mobil reichen sie bis 12 px an den Rand.
  - Das Vorschlagsfeld der Suche zeigt Herkunft und „Häufig gesucht“, nur Begriffe mit mindestens zwei Treffern.
  - Die Leiste ist neutral. Nur die aktive Station leuchtet sehr leicht in ihrer Farbe.
- **Logos und Icons:**
  - Lucide-Icons (lucide-static 1.78.0) als einzelne SVGs, eingesetzt vom Builder.
  - Im Kopf steht das Logo des AI+D Lab in Textfarbe.
  - Der Leerzustand zeigt blasse Katalogzeilen mit der Lucide-Lupe, ohne Gesicht.
- **Bewegung und Fußzeile:**
  - Weiches Scrollen bei allen Sprüngen. Bereiche und Stationen landen 88 px unter der Oberkante. Mit „Bewegung reduzieren“ wird nicht animiert.
  - Fußzeile: Stand, Studiengang · AID-Lab · HfG, Impressum und Datenschutz der HfG, Lizenzen.

## Technische Fallstricke

- **Container:** `.site` ist ein Size-Container, alle Umbrüche laufen über `@container site`. Regeln auf `.site` selbst innerhalb dieser Abfragen greifen nicht.
- **Leiste:** sitzt mit `position: sticky` am Ende von `.site`, nicht `fixed`, damit die Review-Seite Breiten simulieren kann.
- **Grundregeln** stehen in `:where(...)`, damit Bauteile sie überschreiben können.
- **Sprünge** laufen per Skript (`scrollIntoView` mit `behavior`). Nach `pushState` markiert `.ist-ziel` das Ziel statt `:target`. Beim Laden mit Anker korrigiert das Skript nach dem Sprung des Browsers, auch nach `load`.
- **Suche bleibt stabil:** Die Liste hat Mindesthöhe; beim Tippen springt die Seite direkt auf die Schwelle, an der die Suche schwebt. `/` fokussiert sofort.
- **Review-Seite (`tools/review-bauen.py`):**
  - Sie entfernt Zeilen mit `html:has(`.
  - Ihre CSS darf Knöpfe nicht allgemein stylen; das hatte „Inhalt“ in der Leiste vergrößert.
  - Sie darf kein `scroll-padding` setzen, das rechnete den Versatz doppelt.
- **Favicon-SVGs** mit `prefers-color-scheme` werden im Dunkelmodus weiß. Die Darstellung färbt deshalb per Filter ein.
- **Werkzeuge:**
  - `sips` rendert unter macOS 26 auch SVG.
  - Die svgl-Liste wird vor dem Thread-Pool geladen; parallel geladen sahen Threads eine halbe Liste.
  - Die Werkzeuge importieren `quellenbasis` aus `tools/`, also nicht mit `python3 -I` starten.
- **Tests in Ego Lite:**
  - Breiten-Emulation nach jedem `goto` neu setzen.
  - Ohne JavaScript Anker per `goto` laden; Klicks hängen dort.
  - Ein neues Pages-Zertifikat braucht nach „approved“ noch etwa eine Minute bis zur Auslieferung.

## Fremdcode und Fremd-Assets

- **Keine Paketinstallation:** Es gibt keine npm- oder pip-Abhängigkeiten. Neue Pakete, MCPs oder Skills nur nach Rücksprache.
- **Lucide:**
  - Herkunft: Tarball aus der npm-Registry.
  - Prüfung: sha512 gegen die Registry, Version mindestens 14 volle Tage alt.
  - Nur die nötigen SVGs werden entnommen, Herkunft und sha256 je Datei stehen in `tools/icons/QUELLEN.txt`.
- **Weitere Quellen:**
  - Schriften: `docs/fonts/QUELLEN.txt`
  - AI+D-Logo: `tools/marken/QUELLEN.txt`
  - svgl-Logos: Marken der Anbieter, Hinweis in der Fußzeile
