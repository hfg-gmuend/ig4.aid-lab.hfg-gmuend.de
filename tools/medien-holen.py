#!/usr/bin/env python3
"""Holt Logos und einzelne Vorschaubilder einmalig und legt sie lokal ab.

Zur Laufzeit lädt die Website nichts von Dritten: Bilder liegen unter docs/medien/,
die Zuordnung steht in data/medien.json. Reihenfolge je Host (Rons Vorgabe aus Runde 3):
zuerst ein SVG-Logo von svgl.app, sonst das Favicon der Originalseite, sonst ein Platzhalter.

  python3 tools/medien-holen.py              fehlende Hosts holen (svgl, sonst Favicon)
  python3 tools/medien-holen.py --svgl       zusätzlich vorhandene Favicons durch svgl-Logos ersetzen, wo es eins gibt
  python3 tools/medien-holen.py --neu        alle Logos neu holen
  python3 tools/medien-holen.py --vorschau   zusätzlich Vorschaubilder (og:image) der Live-Kerne
  python3 tools/medien-holen.py --farben     ohne Netz: nur die Darstellung der vorhandenen Logos neu bestimmen

svgl.app: freie API ohne Anmeldung (https://svgl.app/docs/api), die Liste wird je Lauf einmal geladen.
Die Logos bleiben Marken der jeweiligen Anbieter.

Rastergrafiken werden mit dem macOS-Werkzeug `sips` verkleinert und als PNG oder JPEG gespeichert.
Jedes Logo bekommt eine Darstellung im Kreis (wie auf alasdairmonk.com), damit es in Hell und Dunkel sichtbar bleibt:
  voll     das Bild hat eine eigene, nicht einfarbige Fläche und füllt den Kreis
  flaeche  eigene einfarbige Fläche: Kreis in dieser Farbe, Glyphe darin
  akzent   einfarbige farbige Glyphe: Kreis in der Markenfarbe, Glyphe weiß oder bei hellen Farben schwarz
  tinte    einfarbige schwarze oder graue Glyphe: folgt dem Farbmodus (schwarz auf Weiß, weiß auf Dunkelgrau)
  weiss    mehrfarbige Glyphe auf weißem Kreis
  dunkel   helle Glyphe auf dunklem Kreis
Dazu misst das Skript die Glyphe und setzt `skala` und `versatz`, damit jede Glyphe gleich groß und mittig im Kreis steht.
Nur Python-Standardbibliothek.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html.parser import HTMLParser
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from urllib.parse import urljoin, urlsplit
import zlib

from quellenbasis import DOCS, EINSTIEGE, KATALOG, LINK, ROOT, canonical, is_public, lies_abschnitte, slug

MANIFEST = ROOT / "data" / "medien.json"
ICONS = DOCS / "medien" / "icons"
VORSCHAU = DOCS / "medien" / "vorschau"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
PLATTFORM_HOSTS = ["github.com", "x.com", "instagram.com", "reddit.com", "youtube.com"]


def host_von(url):
    return (urlsplit(url).hostname or "").lower().removeprefix("www.")


def holen(url, limit, akzeptiere_html=False):
    anfrage = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,image/*,*/*;q=0.8", "Accept-Language": "de,en;q=0.8"})
    with urllib.request.urlopen(anfrage, timeout=12) as antwort:
        daten = antwort.read(limit + 1)
        if len(daten) > limit and not akzeptiere_html:
            raise ValueError("zu groß")
        return antwort.geturl(), antwort.headers.get("Content-Type", ""), daten[:limit]


class Kopf(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.icons, self.bilder = [], []

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "link" and "icon" in a.get("rel", "").lower() and a.get("href"):
            self.icons.append(a)
        if tag == "meta" and a.get("content") and (a.get("property") in ("og:image", "og:image:url") or a.get("name") in ("twitter:image", "twitter:image:src")):
            self.bilder.append(a["content"])


def art(daten):
    if daten.startswith(b"\x89PNG"):
        return "png"
    if daten[:4] == b"\x00\x00\x01\x00":
        return "ico"
    if daten[:3] == b"\xff\xd8\xff":
        return "jpg"
    if daten[:4] == b"GIF8":
        return "gif"
    if daten[:4] == b"RIFF" and daten[8:12] == b"WEBP":
        return "webp"
    kopf = daten[:2048].lstrip().lower()
    if kopf.startswith(b"<svg") or (kopf.startswith(b"<?xml") and b"<svg" in kopf):
        return "svg"
    return None


def svg_sauber(daten):
    text = daten.decode("utf-8", "replace").lower()
    return not any(m in text for m in ("<script", "javascript:", "onload=", "onerror=", "<foreignobject", "xlink:href=\"http", "href=\"http"))


def kandidaten(seite_url, html):
    kopf = Kopf()
    try:
        kopf.feed(html.decode("utf-8", "replace"))
    except Exception:
        pass

    def gewicht(a):
        href, rel, typ, groessen = a["href"], a.get("rel", "").lower(), a.get("type", "").lower(), a.get("sizes", "").lower()
        if href.lower().endswith(".svg") or "svg" in typ:
            return 0
        zahlen = [int(z) for z in re.findall(r"(\d+)x\d+", groessen)]
        if zahlen and 32 <= max(zahlen) <= 196:
            return 1
        if "apple-touch-icon" in rel:
            return 2
        if href.lower().endswith(".png") or "png" in typ:
            return 3
        return 4

    liste = [urljoin(seite_url, a["href"]) for a in sorted(kopf.icons, key=gewicht)]
    liste.append(urljoin(seite_url, "/favicon.ico"))
    return list(dict.fromkeys(u for u in liste if u.startswith("https://"))), [urljoin(seite_url, b) for b in kopf.bilder]


SVGL_API = "https://api.svgl.app"
SVGL_PRAEFIXE = ("docs.", "developers.", "help.", "app.")
_svgl = None


def svgl_liste():
    """Alle Einträge von svgl.app, einmal je Lauf (Seiten zu 100, wie in der API-Dokumentation)."""
    global _svgl
    if _svgl is None:
        _svgl, seite = [], 1
        while True:
            anfrage = urllib.request.Request(f"{SVGL_API}?page={seite}&limit=100", headers={"User-Agent": "ig4-ressourcen-medien/1.0"})
            with urllib.request.urlopen(anfrage, timeout=20) as antwort:
                daten = json.loads(antwort.read())
                seiten = int(antwort.headers.get("X-Total-Pages") or seite)
            if not daten:
                break
            _svgl += daten
            if seite >= seiten:
                break
            seite += 1
    return _svgl


def svgl_eintrag(host):
    """Logo, dessen Marken-URL auf die Startseite dieses Hosts zeigt (Unterseiten wie docs. zählen zur Marke)."""
    kandidaten = [host] + [host[len(p):] for p in SVGL_PRAEFIXE if host.startswith(p)]
    for ziel in kandidaten:
        for e in svgl_liste():
            for url in (e.get("url"), e.get("brandUrl")):
                teile = urlsplit(url or "")
                if host_von(url or "") == ziel and teile.path in ("", "/"):
                    return e
    return None


def svgl_logo(host):
    e = svgl_eintrag(host)
    if not e:
        return None
    route = e["route"]["light"] if isinstance(e["route"], dict) else e["route"]
    if not route.startswith("https://svgl.app/"):
        return None
    try:
        _, _, daten = holen(route, 60_000)
    except Exception:
        return None
    if art(daten) != "svg" or not svg_sauber(daten):
        return None
    ziel = ICONS / f"{slug(host.replace('.', '-'))}.svg"
    ziel.write_bytes(daten)
    return {"datei": ziel.relative_to(DOCS).as_posix(), "quelle": route, "herkunft": "svgl", "marke": e["title"],
            "sha256": hashlib.sha256(daten).hexdigest(), "bytes": len(daten)}


def raster_normalisieren(rohdatei, ziel, kante, format_="png"):
    args = ["sips", "-s", "format", "jpeg" if format_ == "jpg" else "png", "-Z", str(kante)]
    if format_ == "jpg":
        args += ["-s", "formatOptions", "72"]
    subprocess.run(args + [str(rohdatei), "--out", str(ziel)], check=True, capture_output=True, timeout=30)


def favicon(host, seite_url, arbeit):
    try:
        endurl, typ, html = holen(seite_url, 1_500_000, akzeptiere_html=True)
    except Exception as fehler:
        endurl, html = f"https://{host}/", b""
        try:
            endurl, typ, html = holen(f"https://{host}/", 1_500_000, akzeptiere_html=True)
        except Exception:
            pass
    urls, _ = kandidaten(endurl, html)
    for url in urls:
        try:
            _, _, daten = holen(url, 400_000)
        except Exception:
            continue
        sorte = art(daten)
        if not sorte:
            continue
        name = slug(host.replace(".", "-"))
        if sorte == "svg":
            if not svg_sauber(daten) or len(daten) > 60_000:
                continue
            ziel = ICONS / f"{name}.svg"
            ziel.write_bytes(daten)
        else:
            roh = arbeit / f"{name}.{sorte}"
            roh.write_bytes(daten)
            ziel = ICONS / f"{name}.png"
            try:
                raster_normalisieren(roh, ziel, 64)
            except Exception:
                continue
            if not ziel.exists() or art(ziel.read_bytes()) != "png":
                continue
        inhalt = ziel.read_bytes()
        return {"datei": ziel.relative_to(DOCS).as_posix(), "quelle": url, "herkunft": "favicon",
                "sha256": hashlib.sha256(inhalt).hexdigest(), "bytes": len(inhalt)}
    return None


def logo(host, seite_url, arbeit):
    """svgl zuerst, sonst Favicon."""
    return svgl_logo(host) or favicon(host, seite_url, arbeit)


def vorschau(schluessel, seite_url, arbeit):
    try:
        endurl, _, html = holen(seite_url, 1_500_000, akzeptiere_html=True)
    except Exception:
        return None
    _, bilder = kandidaten(endurl, html)
    for url in bilder:
        if not url.startswith("https://"):
            continue
        try:
            _, _, daten = holen(url, 4_000_000)
        except Exception:
            continue
        sorte = art(daten)
        if sorte not in ("png", "jpg", "webp", "gif"):
            continue
        roh = arbeit / f"v-{schluessel}.{sorte}"
        roh.write_bytes(daten)
        ziel = VORSCHAU / f"{schluessel}.jpg"
        try:
            raster_normalisieren(roh, ziel, 640, "jpg")
        except Exception:
            continue
        inhalt = ziel.read_bytes()
        return {"datei": ziel.relative_to(DOCS).as_posix(), "quelle": url, "seite": seite_url, "sha256": hashlib.sha256(inhalt).hexdigest(), "bytes": len(inhalt)}
    return None


# ── Darstellung im Kreis ─────────────────────────────────
DUNKEL_GRUND = "#171717"


def png_pixel(pfad):
    """RGBA-Pixel einer PNG-Datei (8 Bit, ohne Interlacing), wie sips sie schreibt."""
    daten = pfad.read_bytes()
    pos, idat, kopf, palette, trns = 8, b"", None, None, b""
    while pos < len(daten):
        laenge, = struct.unpack(">I", daten[pos:pos + 4])
        typ, inhalt = daten[pos + 4:pos + 8], daten[pos + 8:pos + 8 + laenge]
        pos += 12 + laenge
        if typ == b"IHDR":
            kopf = struct.unpack(">IIBBBBB", inhalt)
        elif typ == b"PLTE":
            palette = [tuple(inhalt[i:i + 3]) for i in range(0, len(inhalt), 3)]
        elif typ == b"tRNS":
            trns = inhalt
        elif typ == b"IDAT":
            idat += inhalt
    breite, hoehe, tiefe, farbtyp, _, _, interlace = kopf
    if tiefe != 8 or interlace or farbtyp not in (0, 2, 3, 4, 6):
        raise ValueError(f"PNG-Form nicht unterstützt ({tiefe} Bit, Farbtyp {farbtyp}, Interlace {interlace})")
    n = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[farbtyp]
    roh, zeile = zlib.decompress(idat), breite * n
    pixel, vorher = [], bytearray(zeile)
    for y in range(hoehe):
        filter_ = roh[y * (zeile + 1)]
        z = bytearray(roh[y * (zeile + 1) + 1:(y + 1) * (zeile + 1)])
        for i in range(zeile):
            a = z[i - n] if i >= n else 0
            b, c = vorher[i], (vorher[i - n] if i >= n else 0)
            if filter_ == 1:
                z[i] = (z[i] + a) & 255
            elif filter_ == 2:
                z[i] = (z[i] + b) & 255
            elif filter_ == 3:
                z[i] = (z[i] + (a + b) // 2) & 255
            elif filter_ == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                z[i] = (z[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        for x in range(breite):
            v = z[x * n:(x + 1) * n]
            if farbtyp == 6:
                pixel.append(tuple(v))
            elif farbtyp == 2:
                pixel.append((*v, 255))
            elif farbtyp == 0:
                pixel.append((v[0], v[0], v[0], 255))
            elif farbtyp == 4:
                pixel.append((v[0], v[0], v[0], v[1]))
            else:
                pixel.append((*palette[v[0]], trns[v[0]] if v[0] < len(trns) else 255))
        vorher = z
    return breite, hoehe, pixel


def leuchtdichte(r, g, b):
    def kanal(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * kanal(r) + 0.7152 * kanal(g) + 0.0722 * kanal(b)


def kontrast(l1, l2):
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def hexfarbe(rgb):
    return "#%02x%02x%02x" % tuple(round(v) for v in rgb)


GLYPHE_ZIEL = 52  # Prozent des Kreisdurchmessers für die längere Seite der Glyphe
KACHEL_ZIEL = 60  # eckige App-Icons mit eigener Fläche (YouTube, Instagram): ganze Kachel sichtbar
RUND_SKALA = 84  # runde Logos mit eigener Fläche (Reddit, doi): etwas kleiner im Kreis der eigenen Randfarbe


def abdunkeln_bis_weiss_lesbar(rgb):
    """Dunkelt eine Markenfarbe schrittweise ab, bis weiße Schrift darauf mindestens 3:1 erreicht."""
    farbe = rgb
    for _ in range(40):
        if kontrast(1.0, leuchtdichte(*farbe)) >= 3:
            break
        farbe = tuple(v * 0.94 for v in farbe)
    return farbe


def darstellung(datei, arbeit):
    """Bestimmt, wie ein Logo im Kreis erscheint. Rendert es mit sips auf 64 px und wertet die Pixel aus."""
    png = Path(arbeit) / f"analyse-{datei.stem}-{datei.suffix[1:]}.png"
    subprocess.run(["sips", "-s", "format", "png", "-Z", "64", str(datei), "--out", str(png)], check=True, capture_output=True, timeout=30)
    w, h, px = png_pixel(png)
    seite = max(w, h)
    cx, cy, radius = (w - 1) / 2, (h - 1) / 2, min(w, h) * 0.46
    abstand = lambda i: (((i % w) - cx) ** 2 + ((i // w) - cy) ** 2) ** 0.5
    im_kreis = [p for i, p in enumerate(px) if abstand(i) <= radius]
    abdeckung = sum(1 for p in im_kreis if p[3] >= 200) / len(im_kreis)

    def gleichfarbig(menge, toleranz=0.03):
        deckend = [p for p in menge if p[3] >= 230]
        if len(deckend) < (1 - toleranz) * len(menge):
            return None
        mitte = tuple(sorted(p[k] for p in deckend)[len(deckend) // 2] for k in range(3))  # Median, robust gegen Glyphenteile
        aus = sum(1 for p in menge if p[3] < 230 or sum((p[k] - mitte[k]) ** 2 for k in range(3)) ** 0.5 >= 30)
        return mitte if aus / len(menge) <= toleranz else None

    def masse(ist_glyphe, grenze, ziel=GLYPHE_ZIEL):
        """Skala und Versatz, damit die Glyphe `ziel` Prozent des Kreises einnimmt und mittig steht."""
        punkte = [(i % w, i // w) for i, p in enumerate(px) if ist_glyphe(p)]
        if not punkte:
            return {"skala": 56}
        xs, ys = [x for x, _ in punkte], [y for _, y in punkte]
        breite, hoehe = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
        anteil = max(breite, hoehe) / seite
        skala = max(grenze[0], min(grenze[1], round(ziel / anteil)))
        # Versatz der Glyphenmitte gegenüber der Bildmitte, in Prozent der Bildgröße
        dx = round(-((min(xs) + max(xs) + 1) / 2 - w / 2) / w * 100)
        dy = round(-((min(ys) + max(ys) + 1) / 2 - h / 2) / h * 100)
        ergebnis = {"skala": skala}
        if abs(dx) >= 3 or abs(dy) >= 3:
            ergebnis["versatz"] = [dx, dy]
        return ergebnis

    if abdeckung >= 0.9:
        # Querformat (etwa YouTube): als ganze Kachel kleiner auf Weiß, damit die Form erkennbar bleibt.
        if abs(w - h) > 0.05 * max(w, h):
            return {"art": "weiss", **masse(lambda p: p[3] >= 24, (36, 100), KACHEL_ZIEL)}
        kante = [p for i, p in enumerate(px) if min(i % w, i // w, w - 1 - i % w, h - 1 - i // w) < 2]
        ring = [p for i, p in enumerate(px) if radius - 5 <= abstand(i) <= radius]
        rand = gleichfarbig(kante)
        innen = gleichfarbig(ring, 0.12)
        nah = lambda a, b: sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5 < 40
        if rand and (not innen or nah(rand, innen)):
            anders = lambda p: p[3] >= 128 and sum((p[k] - rand[k]) ** 2 for k in range(3)) ** 0.5 >= 40
            return {"art": "flaeche", "grund": hexfarbe(rand), **masse(anders, (56, 150))}
        if innen:
            ecken = [p for i, p in enumerate(px) if abstand(i) > min(w, h) / 2 + 1]
            ecken_deckend = sum(1 for p in ecken if p[3] >= 128) / max(1, len(ecken))
            if rand:
                # Scheibe auf hellem Quadrat (doi): so groß, dass der Rand des Quadrats verschwindet.
                gleich = lambda p: p[3] >= 200 and nah(p, innen)
                scheibe = max((abstand(i) for i, p in enumerate(px) if gleich(p)), default=min(w, h) / 2)
                return {"art": "flaeche", "grund": hexfarbe(innen), "skala": max(100, min(150, round(min(w, h) / 2 / scheibe * 100) + 2))}
            if ecken_deckend < 0.25:
                # Runde Scheibe ohne Hintergrund (Reddit, Berkeley): etwas kleiner im Kreis der Scheibenfarbe.
                return {"art": "flaeche", "grund": hexfarbe(innen), "skala": RUND_SKALA}
            # Abgerundete Kachel in einer Farbe (ElevenLabs): Kreis in dieser Farbe, Glyphe normiert.
            anders = lambda p: p[3] >= 128 and not nah(p, innen)
            return {"art": "flaeche", "grund": hexfarbe(innen), **masse(anders, (56, 150))}
        # Eckig mit eigener Fläche (Instagram, Herdr, Node-RED, Storybook): ganze Kachel kleiner auf Weiß.
        return {"art": "weiss", **masse(lambda p: p[3] >= 24, (36, 100), KACHEL_ZIEL)}

    sichtbar = lambda p: p[3] >= 128
    gemalt = lambda p: p[3] >= 24  # auch blasse Ebenen (etwa Remotion) zählen zur Größe
    glyphe = [p[:3] for p in px if sichtbar(p)]
    gruppen = {}
    for p in glyphe:
        gruppen.setdefault(tuple(v >> 4 for v in p), []).append(p)
    groesste = max(gruppen.values(), key=len)
    haupt = tuple(sum(p[k] for p in groesste) / len(groesste) for k in range(3))
    einfarbig = sum(1 for p in glyphe if sum((a - b) ** 2 for a, b in zip(p, haupt)) ** 0.5 < 70) / len(glyphe)
    l_haupt = leuchtdichte(*haupt)
    chroma = (max(haupt) - min(haupt)) / 255
    mass = masse(gemalt, (36, 100))
    if einfarbig >= 0.97:
        if chroma < 0.1:
            if l_haupt > 0.8:
                return {"art": "dunkel", "grund": DUNKEL_GRUND, **mass}
            return {"art": "tinte", **mass}
        # Farbige Glyphe: Kreis in der Markenfarbe wie Heroku auf alasdairmonk.com
        if kontrast(1.0, l_haupt) >= 3:
            return {"art": "akzent", "grund": hexfarbe(haupt), "glyphe": "hell", **mass}
        if kontrast(0.0, l_haupt) >= 7:
            return {"art": "akzent", "grund": hexfarbe(haupt), "glyphe": "dunkel", **mass}
        return {"art": "akzent", "grund": hexfarbe(abdunkeln_bis_weiss_lesbar(haupt)), "glyphe": "hell", **mass}
    sichtbar_auf_weiss = sum(1 for p in glyphe if kontrast(leuchtdichte(*p), 1.0) >= 2) / len(glyphe)
    if sichtbar_auf_weiss >= 0.75:
        return {"art": "weiss", **mass}
    return {"art": "dunkel", "grund": DUNKEL_GRUND, **mass}


def darstellungen_setzen(icons):
    """Misst jedes Logo. Ein Feld `anpassung` im Eintrag überschreibt die Messung nach Augenmaß (Rons Review, Runde 4)."""
    with tempfile.TemporaryDirectory() as tmp:
        for eintrag in icons.values():
            gemessen = darstellung(DOCS / eintrag["datei"], tmp)
            anpassung = eintrag.get("anpassung") or {}
            if anpassung.get("art") and anpassung["art"] != gemessen["art"]:
                gemessen = {k: v for k, v in gemessen.items() if k in ("skala", "versatz")}
            eintrag["darstellung"] = {**gemessen, **{k: v for k, v in anpassung.items() if k != "warum"}}
            if anpassung:
                eintrag["darstellung"]["angepasst"] = True
    return Counter(e["darstellung"]["art"] for e in icons.values())


def links_der_quelle():
    """Hauptlinks des Katalogs, Ziele der Einstiege und Live-Kerne (für Vorschaubilder)."""
    seiten, kerne = {}, []
    for ab in lies_abschnitte():
        if ab.h2 == KATALOG and ab.h3:
            for _, zellen in ab.zeilen:
                treffer = [u for _, u in LINK.findall(zellen[0]) if is_public(u)]
                if treffer:
                    seiten.setdefault(host_von(treffer[0]), treffer[0])
        if ab.h2 == EINSTIEGE and ab.h3:
            for _, zellen in ab.zeilen:
                treffer = LINK.search(zellen[1]) if len(zellen) > 1 else None
                if treffer and is_public(treffer.group(2)):
                    seiten.setdefault(host_von(treffer.group(2)), treffer.group(2))
                    if zellen[0] == "Live-Kern":
                        kerne.append(treffer.group(2))
    for h in PLATTFORM_HOSTS:
        seiten.setdefault(h, f"https://{h}/")
    return seiten, kerne


def main():
    if not shutil.which("sips"):
        raise SystemExit("sips fehlt (macOS-Werkzeug zum Verkleinern der Bilder).")
    neu = "--neu" in sys.argv[1:]
    mit_svgl = "--svgl" in sys.argv[1:]
    mit_vorschau = "--vorschau" in sys.argv[1:]
    nur_farben = "--farben" in sys.argv[1:]
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    if nur_farben:
        arten = darstellungen_setzen(manifest["icons"])
        MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Darstellung für {len(manifest['icons'])} Favicons: " + ", ".join(f"{n} {a}" for a, n in arten.most_common()) + ".")
        return
    icons = {} if neu else manifest.get("icons", {})
    vorschauen = manifest.get("vorschau", {})
    ICONS.mkdir(parents=True, exist_ok=True)
    seiten, kerne = links_der_quelle()
    offen = {h: u for h, u in seiten.items() if h not in icons or not (DOCS / icons[h]["datei"]).exists()}
    if mit_svgl:
        svgl_liste()
        for h in seiten:
            if h not in offen and icons[h].get("herkunft") != "svgl" and svgl_eintrag(h):
                offen[h] = seiten[h]

    with tempfile.TemporaryDirectory() as tmp:
        arbeit = Path(tmp)
        # svgl-Liste einmal vorab laden: Parallel geladen sahen einzelne Threads eine halb gefüllte Liste.
        if offen:
            svgl_liste()
        with ThreadPoolExecutor(max_workers=8) as pool:
            ergebnisse = dict(zip(offen, pool.map(lambda hu: logo(hu[0], hu[1], arbeit), offen.items())))
        for h, wert in ergebnisse.items():
            if wert:
                icons[h] = {**wert, "geholt": date.today().isoformat()}
        if mit_vorschau:
            VORSCHAU.mkdir(parents=True, exist_ok=True)
            schluessel = {canonical(u): slug(canonical(u).split("://", 1)[1]) for u in kerne}
            with ThreadPoolExecutor(max_workers=6) as pool:
                bilder = dict(zip(kerne, pool.map(lambda u: vorschau(schluessel[canonical(u)], u, arbeit), kerne)))
            for u, wert in bilder.items():
                if wert:
                    vorschauen[canonical(u)] = {**wert, "geholt": date.today().isoformat()}

    fehlend = sorted(h for h in seiten if h not in icons)
    # Hosts, die die Quelle nicht mehr verlinkt, fallen aus dem Manifest
    icons = {h: e for h, e in icons.items() if h in seiten}
    # Dateien, auf die kein Eintrag mehr zeigt (etwa ein Favicon, das ein svgl-Logo ersetzt hat), entfernen
    benutzt = {e["datei"] for e in icons.values()}
    for datei in ICONS.iterdir():
        if datei.is_file() and datei.relative_to(DOCS).as_posix() not in benutzt:
            datei.unlink()
    arten = darstellungen_setzen(icons)
    manifest = {
        "hinweis": "Favicons und Vorschaubilder der verlinkten Seiten, einmalig geholt und lokal abgelegt. Rechte bei den jeweiligen Anbietern.",
        "icons": dict(sorted(icons.items())),
        "vorschau": dict(sorted(vorschauen.items())),
        "ohneIcon": fehlend,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    groesse = sum(v["bytes"] for v in icons.values()) // 1024
    herkunft = Counter(e.get("herkunft", "favicon") for e in icons.values())
    print(f"{len(icons)} von {len(seiten)} Hosts mit Logo ({groesse} KB): {herkunft['svgl']} von svgl.app, {herkunft['favicon']} Favicons. "
          f"Ohne: {', '.join(fehlend) or 'keine'}.")
    print("Darstellung: " + ", ".join(f"{n} {a}" for a, n in arten.most_common()) + ".")
    if mit_vorschau:
        print(f"Vorschaubilder: {len(vorschauen)} von {len(kerne)} Live-Kernen.")


if __name__ == "__main__":
    main()
