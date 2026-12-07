#!/usr/bin/env python3
"""Baut docs/index.html aus data/Quellen.md und data/Ressourcenindex.json.

Die Einstiege nach Aufgabe und der Katalog kommen aus der Markdown-Quelle.
Plattform und Herkunft je Link kommen aus dem Index. Nur Python-Standardbibliothek.
"""
from collections import Counter
from datetime import date
from html import escape
import json
import re
import sys
from urllib.parse import urlsplit

from quellenbasis import (
    DOCS, EINSTIEGE, KATALOG, LINK, ROLLEN, TOOLS,
    canonical, index_nach_url, inline, is_public, lies_abschnitte, lies_index, slug,
)

PLATTFORMEN = ["GitHub", "X", "Instagram", "Reddit", "Video", "Web", "HfG"]
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
          "August", "September", "Oktober", "November", "Dezember"]


class Fehler(Exception):
    pass


def attr(text):
    return escape(text, quote=True)


def host(url):
    name = (urlsplit(url).hostname or "").lower()
    return name.removeprefix("www.")


def stand_text(iso):
    tag = date.fromisoformat(iso)
    return f"{tag.day}. {MONATE[tag.month - 1]} {tag.year}"


def baue_katalog(abschnitte, nach_url, warnungen):
    bereiche, ort, ids = [], {}, set()

    def eindeutig(basis):
        kandidat, n = basis, 2
        while kandidat in ids:
            kandidat, n = f"{basis}-{n}", n + 1
        ids.add(kandidat)
        return kandidat

    for ab in abschnitte:
        if ab.h2 != KATALOG or not ab.h3:
            continue
        eintraege = []
        for nr, zellen in ab.zeilen:
            if len(zellen) < 2:
                warnungen.append(f"Zeile {nr}: Tabellenzeile ohne Anmerkung übersprungen.")
                continue
            links = []
            for label, url in LINK.findall(zellen[0]):
                if not is_public(url):
                    continue
                key = canonical(url)
                if key in ort:
                    warnungen.append(f"Zeile {nr}: „{label}“ steht schon unter {ort[key]['id']} und erscheint nur dort.")
                    continue
                eintrag_index = nach_url.get(key)
                if eintrag_index is None:
                    warnungen.append(f"Zeile {nr}: „{label}“ fehlt im Ressourcenindex.")
                plattform = (eintrag_index or {}).get("plattform", "Web")
                links.append({"label": label, "url": url, "key": key, "plattform": plattform})
            if not links:
                continue
            eintrag = {
                "id": eindeutig(f"quelle-{slug(links[0]['label'])}"),
                "links": links,
                "notiz": inline(zellen[1]),
                "aufgaben": [],
                "zeile": nr,
            }
            for link in links:
                ort[link["key"]] = eintrag
            eintraege.append(eintrag)
        if eintraege:
            # Nur Absätze vor der Tabelle sind Bereichstext. Vermerke danach bleiben redaktionell.
            tabelle = ab.zeilen[0][0] if ab.zeilen else float("inf")
            bereiche.append({
                "id": eindeutig(f"bereich-{slug(ab.h3)}"),
                "titel": ab.h3,
                "intro": [inline(text, links=True) for nr, text in ab.absaetze if nr < tabelle],
                "eintraege": eintraege,
            })
    return bereiche, ort


VORAUSSETZUNG = "Voraussetzung"


def baue_aufgaben(abschnitte, ort):
    aufgaben = []
    for ab in abschnitte:
        if ab.h2 != EINSTIEGE or not ab.h3:
            continue
        buchstabe, _, titel = ab.h3.partition(" · ")
        if not titel or len(buchstabe) != 1:
            raise Fehler(f"Zeile {ab.zeile}: Überschrift „{ab.h3}“ braucht die Form „A · Titel“.")
        aufgabe = {
            "buchstabe": buchstabe,
            "titel": titel,
            "id": slug(titel),
            "lead": " ".join(inline(text) for _, text in ab.absaetze),
            "Live-Kern": [],
            "Vertiefung": [],
            "Voraussetzung": [],
        }
        for nr, zellen in ab.zeilen:
            if len(zellen) >= 3 and zellen[0] == VORAUSSETZUNG:
                # Was Studierende für die Station brauchen. Das Ziel muss nicht im Katalog stehen.
                treffer = LINK.search(zellen[1])
                if not treffer or not is_public(treffer.group(2)):
                    raise Fehler(f"Zeile {nr}: Voraussetzung braucht genau einen öffentlichen https-Link.")
                aufgabe[VORAUSSETZUNG].append({"label": treffer.group(1), "url": treffer.group(2), "notiz": inline(zellen[2])})
                continue
            if len(zellen) < 3 or zellen[0] not in ROLLEN:
                raise Fehler(f"Zeile {nr}: Rolle muss {' oder '.join(ROLLEN + (VORAUSSETZUNG,))} sein.")
            rolle, quelle, notiz = zellen[:3]
            treffer = LINK.search(quelle)
            if not treffer or not is_public(treffer.group(2)):
                raise Fehler(f"Zeile {nr}: Quelle braucht genau einen öffentlichen https-Link.")
            label, url = treffer.groups()
            eintrag = ort.get(canonical(url))
            if eintrag is None:
                raise Fehler(f"Zeile {nr}: „{label}“ steht nicht im Katalog. Einstiege nutzen dieselben Ziel-URLs wie der Katalog.")
            katalog_url = next(l["url"] for l in eintrag["links"] if l["key"] == canonical(url))
            aufgabe[rolle].append({"label": label, "url": katalog_url, "notiz": inline(notiz), "eintrag": eintrag})
            # Zeigt die Einstiegsquelle auf einen Begleitlink, nennt die Marke ihn mit.
            begleit = label if canonical(url) != eintrag["links"][0]["key"] else ""
            marke = (buchstabe, titel, aufgabe["id"], rolle, begleit)
            if marke not in eintrag["aufgaben"]:
                eintrag["aufgaben"].append(marke)
        aufgaben.append(aufgabe)
    if not aufgaben:
        raise Fehler(f"Abschnitt „{EINSTIEGE}“ fehlt in Quellen.md.")
    return aufgaben


MEDIEN = TOOLS.parent / "data" / "medien.json"
ICONS = TOOLS / "icons"
# Station: CSS-Klasse, Lucide-Icon, Kurzname in der Leiste
STATIONEN = {"A": ("station-a", "layout-grid", "Material"), "B": ("station-b", "file-text", "Doku"), "C": ("station-c", "clapperboard", "Medien")}
ROLLENNAME = {"Live-Kern": "Vorführung", "Vertiefung": "Vertiefung"}
PLATTFORM_ICON = {"GitHub": "github.com", "X": "x.com", "Instagram": "instagram.com", "Reddit": "reddit.com"}
_icons = {}


def icon(name, klasse=""):
    """Lucide-SVG aus tools/icons inline, ohne Lizenzkommentar (Lizenz liegt unter docs/lizenzen/)."""
    if name not in _icons:
        svg = (ICONS / f"{name}.svg").read_text(encoding="utf-8")
        svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S).strip()
        svg = re.sub(r'\s+class="[^"]*"', "", svg, count=1)
        svg = re.sub(r'\s+(width|height)="24"', "", svg)
        _icons[name] = re.sub(r"\s*\n\s*", " ", svg).replace(" />", "/>").replace("> <", "><")
    zusatz = f" {klasse}" if klasse else ""
    return _icons[name].replace("<svg", f'<svg class="icon{zusatz}" aria-hidden="true" focusable="false"', 1)


def lade_medien():
    if MEDIEN.exists():
        return json.loads(MEDIEN.read_text(encoding="utf-8"))
    return {"icons": {}, "vorschau": {}}


DARSTELLUNGEN = {"voll", "flaeche", "akzent", "tinte", "weiss", "dunkel"}
HEXFARBE = re.compile(r"^#[0-9a-f]{6}$")


def leuchtdichte_hex(farbe):
    kanal = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return sum(f * kanal(int(farbe[i:i + 2], 16) / 255) for f, i in ((0.2126, 1), (0.7152, 3), (0.0722, 5)))


def logo_bild(eintrag, groesse=20, klasse="logo"):
    """Logo im Kreis. Darstellung, Skala und Versatz aus data/medien.json halten es in Hell und Dunkel sichtbar und gleich groß."""
    d = eintrag.get("darstellung") or {}
    art = d.get("art")
    if art not in DARSTELLUNGEN:
        raise Fehler(f"{eintrag['datei']}: Darstellung fehlt. Bitte python3 tools/medien-holen.py --farben ausführen.")
    grund = d.get("grund")
    if grund and not HEXFARBE.match(grund):
        raise Fehler(f"{eintrag['datei']}: Grundfarbe „{grund}“ ist keine Hexfarbe.")
    skala, versatz = d.get("skala", 56), d.get("versatz") or [0, 0]
    if not (isinstance(skala, int) and 30 <= skala <= 150 and all(isinstance(v, int) and abs(v) <= 50 for v in versatz)):
        raise Fehler(f"{eintrag['datei']}: Skala oder Versatz außerhalb des erwarteten Bereichs.")
    stil = [f"--grund:{grund}"] if grund else []
    stil.append(f"--skala:{skala}%")
    if any(versatz):
        stil.append(f"--dx:{versatz[0]}%;--dy:{versatz[1]}%")
    # Feiner Rand nur dort, wo der Kreis sonst mit der Seite verschwimmt: helle und neutrale Kreise.
    # Farbige Kreise bleiben randlos (Runde 4: kein heller Saum bei Design Council, doi, Berkeley).
    mit_rand = art in ("tinte", "weiss", "dunkel") or (grund is not None and leuchtdichte_hex(grund) > 0.75)
    klassen = f"{klasse} logo-{art}" + (" glyphe-dunkel" if d.get("glyphe") == "dunkel" else "") + (" mit-rand" if mit_rand else "")
    return (f'<span class="{klassen}" aria-hidden="true" style="{";".join(stil)}"><img src="{attr(eintrag["datei"])}" alt="" '
            f'width="{groesse}" height="{groesse}" loading="lazy" decoding="async"></span>')


def logo(medien, url, groesse=20):
    eintrag = medien["icons"].get(host(url))
    if eintrag:
        return logo_bild(eintrag, groesse)
    return f'<span class="logo logo-leer" aria-hidden="true">{icon("globe")}</span>'


def kachel(buchstabe):
    klasse, name, _ = STATIONEN[buchstabe]
    return f'<span class="kachel {klasse}" aria-hidden="true">{icon(name)}</span>'


def html_aufgabe(aufgabe, medien):
    karten = []
    for k in aufgabe["Live-Kern"]:
        vorschau = medien["vorschau"].get(canonical(k["url"]))
        if vorschau:
            bild = f'<img src="{attr(vorschau["datei"])}" alt="" width="640" height="360" loading="lazy" decoding="async">'
        else:
            bild = f'<span class="bild-leer">{logo(medien, k["url"], 40)}</span>'
        karten.append(
            f'<li class="karte"><span class="karte-bild" aria-hidden="true">{bild}</span>'
            f'<span class="karte-kopf">{logo(medien, k["url"])}<a href="{attr(k["url"])}">{escape(k["label"])}</a></span>'
            f'<span class="host">{escape(host(k["url"]))}</span><p>{k["notiz"]}</p></li>'
        )
    tiefer = "".join(
        f'<li>{logo(medien, v["url"])}<div class="tiefer-text"><a href="#{v["eintrag"]["id"]}">{escape(v["label"])}'
        f'<span class="visually-hidden">, Eintrag im Katalog</span></a><p>{v["notiz"]}</p></div>'
        f'<span class="ziel" aria-hidden="true">Im Katalog{icon("arrow-right")}</span></li>'
        for v in aufgabe["Vertiefung"]
    )
    b = aufgabe["buchstabe"]
    tid = aufgabe["id"]
    teile = [
        f'<article class="task station {STATIONEN[b][0]}" id="{tid}" aria-labelledby="{tid}-titel">',
        f'<div class="station-kopf">{kachel(b)}<div><h3 id="{tid}-titel">{escape(aufgabe["titel"])}</h3>'
        f'<p class="station-marke">Station {escape(b)}</p></div></div>',
        f'<p class="task-lead">{aufgabe["lead"]}</p>' if aufgabe["lead"] else "",
    ]
    if aufgabe[VORAUSSETZUNG]:
        punkte = "".join(
            f'<li><a href="{attr(v["url"])}">{logo(medien, v["url"], 12)}<span>{escape(v["label"])}</span>'
            f'<span class="visually-hidden">. {v["notiz"]}</span></a></li>'
            for v in aufgabe[VORAUSSETZUNG]
        )
        teile.append(f'<div class="voraussetzungen"><p class="vs-titel" id="{tid}-vs">Du brauchst</p>'
                     f'<ul role="list" aria-labelledby="{tid}-vs">{punkte}</ul></div>')
    if karten:
        teile.append(f'<h4 class="group">In der Vorführung</h4><ul class="cores" role="list">{"".join(karten)}</ul>')
    if tiefer:
        teile.append(f'<h4 class="group">Vertiefungen im Katalog</h4><ul class="deeper" role="list">{tiefer}</ul>')
    teile.append("</article>")
    return "".join(teile)


def html_eintrag(eintrag, mehrdeutig, medien):
    haupt, *begleit = eintrag["links"]
    plattformen = list(dict.fromkeys(l["plattform"] for l in eintrag["links"]))
    aufgaben = " ".join(sorted({b.lower() for b, *_ in eintrag["aufgaben"]}))
    tags = "".join(
        f'<a class="tag {STATIONEN[b][0]}" href="#{tid}"><span class="punkt" aria-hidden="true"></span>{escape(b)}'
        f'<span class="visually-hidden"> {escape(titel)}</span> · {escape(ROLLENNAME[rolle])}'
        f'{": " + escape(begleit) if begleit else ""}</a>'
        for b, titel, tid, rolle, begleit in sorted(eintrag["aufgaben"], key=lambda m: (m[0], m[3], m[4]))
    )
    meta = f'<p class="meta">{tags}</p>' if tags else ""
    titel = (f'<div class="entry-head"><h4 class="entry-title"><a href="{attr(haupt["url"])}">{escape(haupt["label"])}</a></h4>'
             f'<span class="entry-host">{escape(host(haupt["url"]))}</span></div>')
    notiz = f'<p class="note">{eintrag["notiz"]}</p>'
    liste = ""
    if begleit:
        punkte = []
        for link in begleit:
            prefix = f'<span class="visually-hidden">{escape(haupt["label"])}: </span>' if link["label"] in mehrdeutig else ""
            via = f' <span class="via">{escape(link["plattform"])}</span>' if link["plattform"] not in ("Web", haupt["plattform"]) else ""
            punkte.append(f'<li><a href="{attr(link["url"])}">{prefix}{escape(link["label"])}</a>{via}</li>')
        liste = f'<ul class="companions" role="list" aria-label="Begleitlinks zu {attr(haupt["label"])}">{"".join(punkte)}</ul>'
    return (
        f'<li class="entry" id="{eintrag["id"]}" data-aufgaben="{aufgaben}" data-herkunft="{attr(" ".join(plattformen))}">'
        f"{logo(medien, haupt['url'])}{titel}{notiz}{liste}{meta}</li>"
    )


def html_bereich(bereich, mehrdeutig, medien):
    bid = bereich["id"]
    intro = "".join(f'<p class="intro">{p}</p>' for p in bereich["intro"])
    eintraege = "".join(html_eintrag(e, mehrdeutig, medien) for e in bereich["eintraege"])
    return (
        f'<section class="collection" id="{bid}" aria-labelledby="{bid}-titel">'
        f'<div class="collection-head"><h3 id="{bid}-titel">{escape(bereich["titel"])}</h3>'
        f'<p class="count">{len(bereich["eintraege"])} Einträge</p>{intro}</div>'
        f'<ul class="entries" role="list">{eintraege}</ul></section>'
    )


def html_index(aufgaben, bereiche, anzahl):
    def punkt(href, label, zahl=None, vorn=""):
        z = f'<span class="si-zahl">{zahl}</span>' if zahl is not None else ""
        return f'<li><a href="{href}">{vorn}<span class="si-text">{label}</span>{z}</a></li>'
    katalog = "".join(punkt(f'#{b["id"]}', escape(b["titel"]), len(b["eintraege"])) for b in bereiche)
    stationen = "".join(
        punkt(f'#{a["id"]}', escape(a["titel"]), vorn=f'<span class="si-punkt {STATIONEN[a["buchstabe"]][0]}" aria-hidden="true"></span>')
        for a in aufgaben
    )
    return (
        f'<ul role="list">{punkt("#katalog", "Katalog", anzahl)}<li><ul role="list" class="si-unter">{katalog}</ul></li>'
        f'{punkt("#einstiege", "Einstiege")}<li><ul role="list" class="si-unter">{stationen}</ul></li></ul>'
    )


def html_wege(aufgaben):
    """Die drei Stationen auf einen Blick, oben in den Einstiegen."""
    wege = []
    for a in aufgaben:
        b = a["buchstabe"]
        werkzeuge = " · ".join(escape(k["label"]) for k in a["Live-Kern"])
        wege.append(
            f'<li class="weg {STATIONEN[b][0]}"><a href="#{a["id"]}">{kachel(b)}'
            f'<span class="weg-text"><span class="weg-marke">Station {escape(b)}</span>'
            f'<span class="weg-titel">{escape(a["titel"])}</span>'
            f'{f"<span class=weg-werkzeuge>{werkzeuge}</span>" if werkzeuge else ""}</span>'
            f'<span class="weg-pfeil" aria-hidden="true">{icon("arrow-right")}</span></a></li>'
        )
    return "".join(wege)


def html_leiste(aufgaben):
    """Schwebende Leiste: neutrale Icons, nur die aktive Station leuchtet in ihrer Farbe."""
    punkte = [
        f'<li><a href="#katalog" data-schnell="suche">{icon("search")}'
        '<span class="leiste-text">Suche<span class="visually-hidden"> im Katalog</span></span></a></li>'
    ]
    for a in aufgaben:
        b = a["buchstabe"]
        punkte.append(
            f'<li><a class="{STATIONEN[b][0]}" href="#{a["id"]}" data-station="{b.lower()}">{icon(STATIONEN[b][1])}'
            f'<span class="leiste-text">{escape(STATIONEN[b][2])}<span class="visually-hidden">: Station {escape(b)}, {escape(a["titel"])}</span></span></a></li>'
        )
    punkte.append(
        '<li class="leiste-inhalt"><button type="button" data-index-knopf aria-expanded="false" aria-controls="index-blatt" hidden>'
        f'{icon("table-of-contents")}<span class="leiste-text">Inhalt</span></button></li>'
    )
    return "".join(punkte)


MARKE = TOOLS / "marken" / "aid-logo.svg"
# Suchvorschläge: Werkzeuge der Vorführung und häufige Themen. Angezeigt nur mit mindestens zwei Treffern.
VORSCHLAGSBEGRIFFE = ["Figma", "Storybook", "Herdr", "Kestra", "HyperFrames", "MCP", "Skill", "Review", "Motion", "Video", "Blender", "3D"]


def html_marke():
    """AI+D-Logo aus tools/marken inline, Schwarz wird zur Textfarbe (dunkel also Weiß)."""
    svg = MARKE.read_text(encoding="utf-8").strip()
    if re.search(r"<script|on\w+=|href=", svg, re.I):
        raise Fehler("Logo enthält Skript oder Verweise.")
    svg = svg.replace('"black"', '"currentColor"').replace("\n", "")
    return svg.replace("<svg", '<svg class="mark" role="img" aria-label="AI+D Lab, HfG Schwäbisch Gmünd" width="121" height="32"', 1)


def html_vorschlaege(eintraege):
    norm = lambda t: t.lower()
    texte = [norm(" ".join([e["notiz"]] + [l["label"] for l in e["links"]])) for e in eintraege]
    knoepfe = []
    for begriff in VORSCHLAGSBEGRIFFE:
        treffer = sum(1 for t in texte if norm(begriff) in t)
        if treffer >= 2:
            knoepfe.append(f'<button type="button" class="chip chip-begriff" data-begriff="{attr(begriff)}">{escape(begriff)}'
                           f'<span class="chip-zahl">{treffer}</span></button>')
    return "".join(knoepfe)


def html_herkunft(herkunft, medien):
    knoepfe = []
    for p in PLATTFORMEN:
        if not herkunft[p]:
            continue
        if p in PLATTFORM_ICON and PLATTFORM_ICON[p] in medien["icons"]:
            bild = logo_bild(medien["icons"][PLATTFORM_ICON[p]], 14, "chip-bild")
        else:
            bild = f'<span class="chip-bild" aria-hidden="true">{icon("circle-play" if p == "Video" else "globe")}</span>'
        knoepfe.append(
            f'<button type="button" class="chip" aria-pressed="false" data-herkunft="{p}">'
            f'{bild}{p}<span class="chip-zahl">{herkunft[p]}</span></button>'
        )
    return "".join(knoepfe)


def baue_seite():
    """Erzeugt das HTML der Seite."""
    warnungen = []
    abschnitte = lies_abschnitte()
    index = lies_index()
    nach_url = index_nach_url(index)
    medien = lade_medien()
    bereiche, ort = baue_katalog(abschnitte, nach_url, warnungen)
    aufgaben = baue_aufgaben(abschnitte, ort)
    for a in aufgaben:
        if a["buchstabe"] not in STATIONEN:
            raise Fehler(f"Für Station {a['buchstabe']} fehlt Farbe und Icon in STATIONEN.")

    eintraege = [e for b in bereiche for e in b["eintraege"]]
    links = [l for e in eintraege for l in e["links"]]
    labels = Counter(l["label"] for l in links)
    mehrdeutig = {label for label, n in labels.items() if n > 1}
    herkunft = Counter(p for e in eintraege for p in dict.fromkeys(l["plattform"] for l in e["links"]))
    index_html = html_index(aufgaben, bereiche, len(eintraege))

    ersetzungen = {
        "@STAND@": stand_text(index["stand"]),
        "@STAND_ISO@": index["stand"],
        "@SEITENINDEX@": index_html,
        "@INDEXBLATT@": index_html,
        "@LEISTE@": html_leiste(aufgaben),
        "@WEGE@": html_wege(aufgaben),
        "@MARKE@": html_marke(),
        "@VORSCHLAEGE@": html_vorschlaege(eintraege),
        "@HERKUNFTSFILTER@": html_herkunft(herkunft, medien),
        "@AUFGABEN@": "".join(html_aufgabe(a, medien) for a in aufgaben),
        "@KATALOG@": "".join(html_bereich(b, mehrdeutig, medien) for b in bereiche),
        "@ANZAHL_EINTRAEGE@": str(len(eintraege)),
    }
    html = (TOOLS / "vorlage.html").read_text(encoding="utf-8")
    for platzhalter, wert in ersetzungen.items():
        html = html.replace(platzhalter, wert)
    html = re.sub(r"@ICON:([a-z0-9-]+)@", lambda m: icon(m.group(1)), html)
    rest = re.findall(r"@[A-Z_]+(?::[a-z0-9-]+)?@", html)
    if rest:
        raise Fehler(f"Nicht ersetzte Platzhalter in der Vorlage: {', '.join(sorted(set(rest)))}")
    ohne_icon = sorted({host(l["url"]) for e in eintraege for l in e["links"][:1]} - set(medien["icons"]))
    vertiefungen = sum(len(a["Vertiefung"]) for a in aufgaben)
    bericht = (f"{len(links)} öffentliche Kataloglinks in {len(eintraege)} Einträgen und {len(bereiche)} Bereichen. "
               f"{len(aufgaben)} Einstiege mit {vertiefungen} Vertiefungen. Platzhalter statt Favicon: {', '.join(ohne_icon) or 'keine'}.")
    return html, bericht, warnungen


def main():
    html, bericht, warnungen = baue_seite()
    (DOCS / "index.html").write_text(html, encoding="utf-8")
    for warnung in warnungen:
        print(f"Hinweis: {warnung}", file=sys.stderr)
    print(bericht)


if __name__ == "__main__":
    try:
        main()
    except Fehler as fehler:
        print(f"Abbruch: {fehler}", file=sys.stderr)
        sys.exit(1)
