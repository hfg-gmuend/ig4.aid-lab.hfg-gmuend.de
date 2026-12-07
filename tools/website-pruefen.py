#!/usr/bin/env python3
"""Prüft die gebaute Website unter docs/ gegen die Abnahmekriterien aus Briefing.md.

- Sprungmarken, eindeutige IDs, relative Assetpfade
- jede kanonische URL genau einmal im Katalog, Einstiege mit denselben Ziel-URLs
- alle Indexeinträge mit Rollen aus dem Praxisreview und die im Briefing genannten Vertiefungen
- Inhalt des Veröffentlichungsordners: genau die erwarteten Dateien, keine internen Pfade oder Slack-Links
- Medien und Lizenzen gezielt: jede Datei unter docs/medien/ steht mit passender Prüfsumme in data/medien.json
  und wird von der Seite benutzt, jede Lizenzdatei ist verlinkt und gleicht ihrer Quelle, Schriften und
  Lucide-Icons gleichen den Prüfsummen in ihrer QUELLEN.txt, jedes Favicon hat eine sichtbare Darstellung
Nur Python-Standardbibliothek. Exit-Code 1 bei Fehlern.
"""
from collections import Counter, defaultdict
import hashlib
from html.parser import HTMLParser
import json
import re
import sys
from urllib.parse import urlsplit

from quellenbasis import DOCS, ROOT, TOOLS, canonical, index_nach_url, lies_index

MEDIEN = ROOT / "data" / "medien.json"
GRUNDDATEIEN = {"index.html", "style.css", "katalog.js", ".nojekyll", "CNAME"}
DOMAIN = "ig4.aid-lab.hfg-gmuend.de"  # Repository-Name gleich Adresse, wie bei gamedesign.aid-lab.hfg-gmuend.de
# Lizenzdatei unter docs/lizenzen/ → Quelle, mit der sie übereinstimmen muss
LIZENZEN = {"lizenzen/inter.txt": DOCS / "fonts" / "OFL-Inter.txt", "lizenzen/lucide.txt": TOOLS / "icons" / "LICENSE-lucide.txt"}
DARSTELLUNGEN = {"voll": False, "flaeche": True, "akzent": True, "tinte": False, "weiss": False, "dunkel": True}  # Grundfarbe nötig?

LIVE_KERNE = {
    "material-ordnen": ["Design Superskills", "Figma MCP"],
    "dokumentation-vorbereiten": ["Herdr", "Storybook"],
    "motion-und-medien-ausgeben": ["Kestra", "HyperFrames"],
}
# Briefing.md: auffindbare Vertiefungen, dazu Rons ausdrücklich genannte Ergänzungen.
VERTIEFUNGEN = ["Rounds", "Playwright MCP", "Actova", "Dolly", "Editroom", "ElevenLabs", "Design:OS",
                "Scenario for Blender", "Tripo", "Weave", "Wokwi", "Penpot AI Kit", "OpenPencil"]
VERBOTEN = [".intern", "/Users/", "file://", "slack.com", "Installationen.md", "Quellenbelege", "localhost", "127.0.0.1",
            "Ego Lite", "Abnahme der Website"]
MAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


class Seite(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = Counter()
        self.links = []  # dict(href, text, bereich, aufgabe, eintrag, rolle)
        self.assets = []
        self.stapel = []  # (tag, attrs)
        self.offen = None
        self.ohne_text = []

    def kontext(self, schluessel):
        for tag, attrs in reversed(self.stapel):
            if schluessel(tag, attrs):
                return attrs
        return None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids[attrs["id"]] += 1
        if tag in ("link", "script", "img") and (attrs.get("href") or attrs.get("src")):
            self.assets.append(attrs.get("href") or attrs.get("src"))
        if tag in ("meta", "link", "img", "input", "br"):
            return
        self.stapel.append((tag, attrs))
        if tag == "a":
            eintrag = self.kontext(lambda t, a: t == "li" and "entry" in a.get("class", "").split())
            aufgabe = self.kontext(lambda t, a: t == "article" and "task" in a.get("class", "").split())
            liste = self.kontext(lambda t, a: t == "ul" and a.get("class") in ("cores", "deeper"))
            self.offen = {
                "href": attrs.get("href", ""),
                "klasse": attrs.get("class", ""),
                "text": "",
                "eintrag": eintrag.get("id") if eintrag else None,
                "aufgabe": aufgabe.get("id") if aufgabe else None,
                "rolle": liste.get("class") if liste else None,
            }

    def handle_endtag(self, tag):
        while self.stapel:
            offen, _ = self.stapel.pop()
            if offen == tag:
                break
        if tag == "a" and self.offen:
            self.offen["text"] = " ".join(self.offen["text"].split())
            if not self.offen["text"]:
                self.ohne_text.append(self.offen["href"])
            self.links.append(self.offen)
            self.offen = None

    def handle_data(self, data):
        if self.offen is not None:
            self.offen["text"] += data


def main():
    fehler, hinweise = [], []
    html = (DOCS / "index.html").read_text(encoding="utf-8")
    seite = Seite()
    seite.feed(html)

    # Sprungmarken und IDs
    doppelt = [i for i, n in seite.ids.items() if n > 1]
    if doppelt:
        fehler.append(f"Doppelte IDs: {doppelt}")
    intern = [l for l in seite.links if l["href"].startswith("#")]
    tot = sorted({l["href"] for l in intern if l["href"][1:] not in seite.ids})
    if tot:
        fehler.append(f"Sprungmarken ohne Ziel: {tot}")
    if seite.ohne_text:
        fehler.append(f"Links ohne Text: {seite.ohne_text}")

    # Assets relativ und vorhanden
    for asset in seite.assets:
        teile = urlsplit(asset)
        if teile.scheme or asset.startswith("/"):
            fehler.append(f"Asset nicht relativ: {asset}")
        elif not (DOCS / teile.path).is_file():
            fehler.append(f"Asset fehlt: {asset}")

    # Externe Links
    lokal = [l for l in seite.links if not l["href"].startswith("#") and not urlsplit(l["href"]).scheme]
    for link in lokal:
        if link["href"].startswith("/") or not (DOCS / urlsplit(link["href"]).path).is_file():
            fehler.append(f"Lokaler Link ohne Datei: {link['href']}")
    extern = [l for l in seite.links if not l["href"].startswith("#") and urlsplit(l["href"]).scheme]
    for link in extern:
        teile = urlsplit(link["href"])
        if teile.scheme != "https" or not teile.hostname:
            fehler.append(f"Kein öffentlicher https-Link: {link['href']}")

    # Katalog: jede kanonische URL genau einmal
    katalog = [l for l in extern if l["eintrag"]]
    pro_url = Counter(canonical(l["href"]) for l in katalog)
    mehrfach = [u for u, n in pro_url.items() if n > 1]
    if mehrfach:
        fehler.append(f"Kanonische URLs mehrfach im Katalog: {mehrfach}")
    namen = defaultdict(set)
    for link in katalog:
        namen[link["text"]].add(canonical(link["href"]))
    gleichnamig = {n: len(u) for n, u in namen.items() if len(u) > 1}
    if gleichnamig:
        hinweise.append(f"Gleicher sichtbarer Linktext für verschiedene Quellen (mit unsichtbarem Kontext versehen): {gleichnamig}")

    # Einstiege
    for aufgabe, kerne in LIVE_KERNE.items():
        if aufgabe not in seite.ids:
            fehler.append(f"Einstieg fehlt: #{aufgabe}")
        if f"{aufgabe}-vs" not in seite.ids:
            fehler.append(f"Voraussetzungen fehlen in #{aufgabe}")
            continue
        texte = [l["text"] for l in seite.links if l["aufgabe"] == aufgabe and l["rolle"] == "cores"]
        for kern in kerne:
            if not any(kern in t for t in texte):
                fehler.append(f"Live-Kern „{kern}“ fehlt in #{aufgabe}")
    for link in seite.links:
        if link["rolle"] == "cores" and canonical(link["href"]) not in pro_url:
            fehler.append(f"Live-Kern nicht im Katalog: {link['href']}")
        if link["rolle"] == "cores" and link["href"] not in {l["href"] for l in katalog}:
            fehler.append(f"Live-Kern nutzt eine andere Ziel-URL als der Katalog: {link['href']}")

    vertiefungen = [l for l in seite.links if l["rolle"] == "deeper"]
    gefunden = {}
    for name in VERTIEFUNGEN:
        treffer = [l for l in vertiefungen if name.lower() in l["text"].lower()]
        if treffer:
            gefunden[name] = sorted({l["aufgabe"] for l in treffer})
        else:
            im_katalog = any(name.lower() in l["text"].lower() for l in katalog)
            (hinweise if im_katalog else fehler).append(
                f"„{name}“ ist {'nur im Katalog' if im_katalog else 'nicht auffindbar'}, keine Vertiefung in einem Einstieg."
            )
    dolly = [l for l in vertiefungen if "Dolly" in l["text"]]
    if not any(l["aufgabe"] == "motion-und-medien-ausgeben" and "Produktclip" in l["text"] and "Interface-Detail" in l["text"] for l in dolly):
        fehler.append("Dolly fehlt unter „Motion und Medien ausgeben“ als Vertiefung für einen Produktclip aus einem Interface-Detail.")

    # Index: Einträge mit Rollen aus Rons Praxisreview
    index = lies_index()
    rollen = [e for e in index["ressourcen"] if e.get("vorläufigeRollen")]
    fehlen = [e["titel"] for e in rollen if canonical(e["url"]) not in pro_url]
    if fehlen:
        fehler.append(f"Indexeinträge mit Rolle fehlen im Katalog: {fehlen}")
    nach_url = index_nach_url(index)
    ohne_index = [l["href"] for l in katalog if canonical(l["href"]) not in nach_url]
    if ohne_index:
        fehler.append(f"Kataloglinks ohne Indexeintrag: {ohne_index}")
    rest = [e for e in index["ressourcen"] if canonical(e["url"]) not in pro_url]

    # Veröffentlichungsordner: genaue Liste aus Grunddateien, Schriften, Lizenzen und Medienmanifest
    dateien = sorted(p.relative_to(DOCS).as_posix() for p in DOCS.rglob("*") if p.is_file())
    sha = lambda pfad: hashlib.sha256(pfad.read_bytes()).hexdigest()
    benutzt = {urlsplit(a).path for a in seite.assets} | {urlsplit(l["href"]).path for l in seite.links if not urlsplit(l["href"]).scheme}

    # Schriften: Prüfsummen aus fonts/QUELLEN.txt
    quellen_schrift = (DOCS / "fonts" / "QUELLEN.txt").read_text(encoding="utf-8")
    schriften = dict(re.findall(r"^(\S+\.woff2)\s.*\n\s+sha256 ([0-9a-f]{64})", quellen_schrift, re.M))
    for name, summe in schriften.items():
        pfad = DOCS / "fonts" / name
        if not pfad.is_file():
            fehler.append(f"Schrift fehlt: fonts/{name}")
        elif sha(pfad) != summe:
            fehler.append(f"Prüfsumme von fonts/{name} weicht von fonts/QUELLEN.txt ab")
    css = (DOCS / "style.css").read_text(encoding="utf-8")
    for name in schriften:
        if f"fonts/{name}" not in css:
            fehler.append(f"fonts/{name} wird in style.css nicht benutzt")
    erwartet = set(GRUNDDATEIEN) | {f"fonts/{n}" for n in schriften} | {"fonts/QUELLEN.txt", "fonts/OFL-Inter.txt"}

    # Lizenzen: verlinkt und inhaltsgleich mit ihrer Quelle
    for datei, quelle in LIZENZEN.items():
        erwartet.add(datei)
        if not (DOCS / datei).is_file():
            fehler.append(f"Lizenzdatei fehlt: {datei}")
            continue
        if not quelle.is_file() or (DOCS / datei).read_bytes() != quelle.read_bytes():
            fehler.append(f"{datei} weicht von {quelle.relative_to(ROOT)} ab")
        if datei not in benutzt:
            fehler.append(f"{datei} ist auf der Seite nicht verlinkt")

    # Lucide-Icons (inline in der Seite): Prüfsummen aus tools/icons/QUELLEN.txt
    quellen_icons = dict((n, h) for h, n in re.findall(r"^([0-9a-f]{64})\s+(\S+\.svg)$", (TOOLS / "icons" / "QUELLEN.txt").read_text(encoding="utf-8"), re.M))
    for svg in sorted((TOOLS / "icons").glob("*.svg")):
        if quellen_icons.get(svg.name) != sha(svg):
            fehler.append(f"tools/icons/{svg.name}: Prüfsumme fehlt oder weicht von QUELLEN.txt ab")

    # Medien: Manifest, Prüfsummen, Nutzung und Darstellung
    medien = json.loads(MEDIEN.read_text(encoding="utf-8"))
    eintraege = [("icons", k, e) for k, e in medien["icons"].items()] + [("vorschau", k, e) for k, e in medien["vorschau"].items()]
    ungenutzt = []
    for art, schluessel, e in eintraege:
        datei = e["datei"]
        erwartet.add(datei)
        pfad = DOCS / datei
        if not pfad.is_file():
            fehler.append(f"{art} {schluessel}: Datei {datei} fehlt")
            continue
        if sha(pfad) != e["sha256"] or pfad.stat().st_size != e["bytes"]:
            fehler.append(f"{art} {schluessel}: Prüfsumme oder Größe von {datei} weicht von data/medien.json ab")
        if datei not in benutzt:
            ungenutzt.append(datei)
        if art == "icons":
            d = e.get("darstellung") or {}
            grund = d.get("grund")
            if d.get("art") not in DARSTELLUNGEN:
                fehler.append(f"Favicon {schluessel}: Darstellung fehlt (tools/medien-holen.py --farben)")
            elif DARSTELLUNGEN[d["art"]] and not re.fullmatch(r"#[0-9a-f]{6}", grund or ""):
                fehler.append(f"Favicon {schluessel}: Darstellung „{d['art']}“ ohne gültige Grundfarbe")
            elif d["art"] == "akzent":
                kanal = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
                lum = sum(f * kanal(int(grund[i:i + 2], 16) / 255) for f, i in ((0.2126, 1), (0.7152, 3), (0.0722, 5)))
                if d.get("glyphe") == "dunkel" and (lum + 0.05) / 0.05 < 7:
                    fehler.append(f"Favicon {schluessel}: schwarze Glyphe auf {grund} unter 7:1")
                elif d.get("glyphe") != "dunkel" and 1.05 / (lum + 0.05) < 3:
                    fehler.append(f"Favicon {schluessel}: weiße Glyphe auf {grund} unter 3:1")
            skala, versatz = d.get("skala"), d.get("versatz") or [0, 0]
            if not (isinstance(skala, int) and 30 <= skala <= 150) or any(abs(v) > 50 for v in versatz):
                fehler.append(f"Favicon {schluessel}: Skala {skala} oder Versatz {versatz} außerhalb des Bereichs")
    if ungenutzt:
        fehler.append(f"Mediendateien ohne Verwendung auf der Seite (würden unnötig veröffentlicht): {ungenutzt}")
    fehlende_medien = sorted(a for a in benutzt if a.startswith("medien/") and a not in erwartet)
    if fehlende_medien:
        fehler.append(f"Die Seite benutzt Medien ohne Eintrag in data/medien.json: {fehlende_medien}")

    cname = DOCS / "CNAME"
    if cname.is_file() and cname.read_text(encoding="utf-8").strip() != DOMAIN:
        fehler.append(f"docs/CNAME muss genau {DOMAIN} enthalten")
    fremd = sorted(set(dateien) - erwartet)
    fehlt = sorted(erwartet - set(dateien))
    if fremd:
        fehler.append(f"Unerwartete Dateien in docs/: {fremd}")
    if fehlt:
        fehler.append(f"Erwartete Dateien fehlen in docs/: {fehlt}")
    for datei in dateien:
        if datei.endswith(".svg"):
            svg = (DOCS / datei).read_text(encoding="utf-8", errors="replace").lower()
            for muster in ("<script", "javascript:", "<foreignobject", "onload=", "onerror="):
                if muster in svg:
                    fehler.append(f"{datei} enthält „{muster}“")
            continue
        if not datei.endswith((".html", ".css", ".js", ".txt")):
            continue
        text = (DOCS / datei).read_text(encoding="utf-8")
        for muster in VERBOTEN:
            if muster in text:
                fehler.append(f"{datei} enthält „{muster}“")
        for mail in MAIL.findall(text):
            if not mail.endswith((".woff2", ".css", ".js")):
                fehler.append(f"{datei} enthält eine Mailadresse: {mail}")

    print(f"Seite: {len(seite.ids)} IDs, {len(intern)} interne Sprünge, {len(extern)} externe Links, Assets {len(seite.assets)}.")
    print(f"Katalog: {len(pro_url)} kanonische URLs in {len({l['eintrag'] for l in katalog})} Einträgen, jede genau einmal.")
    print(f"Vertiefungen: " + ", ".join(f"{n} → {', '.join(a)}" for n, a in gefunden.items()))
    print(f"Index: {len(rollen)} von {len(rollen)} Einträgen mit Rolle im Katalog" if not fehlen else "Index: siehe Fehler")
    print(f"Index: {len(rest)} weitere Indexeinträge ohne Rolle erscheinen nicht auf der Website (Rechercheverweise, HfG-Rubrik, Unterseiten).")
    platzhalter = html.count('class="logo logo-leer"')
    print(f"Bilder: {len(seite.assets) - 2} eingebunden, {platzhalter} Platzhalter ohne Favicon.")
    arten = Counter((e.get("darstellung") or {}).get("art") for e in medien["icons"].values())
    herkunft = Counter(e.get("herkunft", "favicon") for e in medien["icons"].values())
    print(f"Medien: {len(medien['icons'])} Logos ({herkunft['svgl']} svgl, {herkunft['favicon']} Favicons) und {len(medien['vorschau'])} Vorschaubilder, Prüfsummen wie data/medien.json, alle benutzt. "
          f"Darstellung: " + ", ".join(f"{n} {a}" for a, n in arten.most_common()) + ".")
    print(f"Lizenzen: {', '.join(LIZENZEN)} verlinkt und gleich ihrer Quelle. Schriften: {len(schriften)} wie fonts/QUELLEN.txt. "
          f"Lucide: {len(quellen_icons)} Icons wie tools/icons/QUELLEN.txt.")
    print(f"docs/: {len(dateien)} Dateien, genau die erwarteten." if not (fremd or fehlt) else "docs/: siehe Fehler")
    for hinweis in hinweise:
        print(f"Hinweis: {hinweis}")
    for f in fehler:
        print(f"FEHLER: {f}", file=sys.stderr)
    print("Ergebnis: bestanden" if not fehler else f"Ergebnis: {len(fehler)} Fehler")
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
