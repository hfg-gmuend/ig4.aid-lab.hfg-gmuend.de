"""Gemeinsame Grundlage für Builder, Indexabgleich und Prüfung.

Liest die redaktionelle Quelle data/Quellen.md und den Ressourcenindex.
Nur Python-Standardbibliothek.
"""
from dataclasses import dataclass, field
from html import escape
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlsplit, urlunsplit

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
QUELLEN = ROOT / "data" / "Quellen.md"
INDEX = ROOT / "data" / "Ressourcenindex.json"
DOCS = ROOT / "docs"

LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
EINSTIEGE = "Einstiege nach Aufgabe"
KATALOG = "Katalog"
ROLLEN = ("Live-Kern", "Vertiefung")


def canonical(url):
    """Normalform wie im Ressourcenindex: Host klein, kein Schrägstrich am Pfadende,
    Query sortiert, X-Pfade klein (Handles sind dort nicht case-sensitiv)."""
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    path = parts.path.rstrip("/") or "/"
    if host in ("x.com", "twitter.com"):
        path = path.lower()
    query = "&".join(sorted(parts.query.split("&"))) if parts.query else ""
    return urlunsplit((parts.scheme, host, path, query, parts.fragment))


def is_public(url):
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    return parts.scheme == "https" and bool(host) and not host.endswith("slack.com")


def slug(text):
    text = text.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.replace(a, b)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:60].strip("-")


def inline(text, links=False):
    """Kleines Inline-Markdown: Code, Fett und optional https-Links. Alles andere wird escaped."""
    out = []
    pos = 0
    for match in LINK.finditer(text):
        out.append(_format(text[pos:match.start()]))
        label, url = match.groups()
        if links and is_public(url):
            out.append(f'<a href="{escape(url, quote=True)}">{_format(label)}</a>')
        else:
            out.append(_format(label))
        pos = match.end()
    out.append(_format(text[pos:]))
    return "".join(out).strip()


def _format(text):
    text = escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)


@dataclass
class Abschnitt:
    h2: str
    h3: str | None
    zeile: int
    absaetze: list = field(default_factory=list)
    zeilen: list = field(default_factory=list)  # (zeilennummer, [zellen])

    @property
    def name(self):
        return f"{self.h2} / {self.h3}" if self.h3 else self.h2


def lies_abschnitte(path=QUELLEN):
    """Zerlegt die Markdown-Quelle in Abschnitte mit Absätzen und Tabellenzeilen."""
    abschnitte = []
    aktuell = None
    h2 = None
    tabelle = False
    for nr, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if line.startswith("## "):
            h2 = line[3:].strip()
            aktuell = Abschnitt(h2, None, nr)
            abschnitte.append(aktuell)
            tabelle = False
        elif line.startswith("### "):
            aktuell = Abschnitt(h2, line[4:].strip(), nr)
            abschnitte.append(aktuell)
            tabelle = False
        elif aktuell is None:
            continue
        elif line.startswith("|"):
            zellen = [z.strip() for z in line.strip().strip("|").split("|")]
            if not tabelle:
                tabelle = True  # Kopfzeile
            elif all(re.fullmatch(r":?-{3,}:?", z) for z in zellen):
                pass
            else:
                aktuell.zeilen.append((nr, zellen))
        elif line.strip():
            tabelle = False
            aktuell.absaetze.append((nr, line.strip()))
        else:
            tabelle = False
    return abschnitte


def alle_links(path=QUELLEN):
    """Jeder http(s)-Link der Quelle mit Abschnitt, Zeile und Linktext."""
    funde = []
    abschnitt = None
    h2 = None
    for nr, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if line.startswith("## "):
            h2 = line[3:].strip()
            abschnitt = h2
            continue
        if line.startswith("### "):
            abschnitt = f"{h2} / {line[4:].strip()}"
            continue
        for label, url in LINK.findall(line):
            if url.startswith(("http://", "https://")):
                funde.append({"abschnitt": abschnitt, "zeile": nr, "linktext": label, "url": url})
    return funde


def lies_index(path=INDEX):
    return json.loads(path.read_text(encoding="utf-8"))


def schreibe_index(daten, path=INDEX):
    path.write_text(json.dumps(daten, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def index_nach_url(daten):
    return {canonical(eintrag["url"]): eintrag for eintrag in daten["ressourcen"]}
