#!/usr/bin/env python3
"""Setzt die Review-Seite für das Design-Feedback zusammen (Runde 5).

Eine Datei mit der Website wie unter docs/, eingebetteten Schriften und Bildern
sowie dem Feedback-Panel. Das Feedback der Vorrunde kommt aus .intern/feedback-runde-N/
(gesichert aus den Sammlungen rundeN-bauteile und rundeN-markierungen des Artefakts).
Ausgabe unter entwurf/ausgabe/ (nicht veröffentlicht):
- ig4-design-review.html        Inhalt für das Artefakt (ohne Dokumentgerüst)
- ig4-design-review-lokal.html  dieselbe Seite als vollständiges Dokument zum lokalen Öffnen
Nur Python-Standardbibliothek.
"""
import base64
import importlib.util
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
ENTWURF = ROOT / "entwurf"
AUSGABE = ENTWURF / "ausgabe"
DOCS = ROOT / "docs"
VORRUNDE_NR = 4
VORRUNDE = ROOT / ".intern" / f"feedback-runde-{VORRUNDE_NR}"
MIME = {".png": "image/png", ".svg": "image/svg+xml", ".jpg": "image/jpeg", ".woff2": "font/woff2"}

spec = importlib.util.spec_from_file_location("website_bauen", ROOT / "tools" / "website-bauen.py")
website = importlib.util.module_from_spec(spec)
spec.loader.exec_module(website)


def daten_uri(pfad):
    return f"data:{MIME[pfad.suffix]};base64,{base64.b64encode(pfad.read_bytes()).decode()}"


def css_ohne_schriften(css):
    css = re.sub(r"@font-face\{[^}]*\}\n?", "", css)
    return "\n".join(z for z in css.splitlines() if "html:has(" not in z)


def schriften():
    regeln = re.findall(r"@font-face\{[^}]*\}", (DOCS / "style.css").read_text(encoding="utf-8"))
    return "\n".join(re.sub(r'url\("(fonts/[^"]+)"\)', lambda m: f"url({daten_uri(DOCS / m.group(1))})", r) for r in regeln)


def vorrunde():
    """Feedback der Vorrunde je Bauteil und je Markierung, mit der Dokument-ID als Schlüssel."""
    ergebnis = {"bauteile": {}, "markierungen": {}}
    for art, ordner in (("bauteile", f"runde{VORRUNDE_NR}-bauteile"), ("markierungen", f"runde{VORRUNDE_NR}-markierungen")):
        for datei in sorted((VORRUNDE / ordner).glob("*.json")):
            dok = json.loads(datei.read_text(encoding="utf-8"))
            ergebnis[art][dok.get("id", datei.stem)] = dok.get("data", dok)
    if not ergebnis["bauteile"]:
        raise SystemExit(f"Kein Feedback der Vorrunde unter {VORRUNDE}.")
    # Als JSON in einem <script>-Block: jedes < maskieren.
    return json.dumps(ergebnis, ensure_ascii=False).replace("<", "\\u003c")


def main():
    html, bericht, _ = website.baue_seite()
    seite = html.split("<!--SEITE-->", 1)[1].split("<!--/SEITE-->", 1)[0].strip()
    # Lokale Lizenzdateien gibt es im Artefakt nicht: Verweise als Text.
    seite = re.sub(r'<a href="lizenzen/[^"]+">([^<]+)</a>', r"\1", seite)
    seite = re.sub(r'src="(medien/[^"]+)"', lambda m: f'src="{daten_uri(DOCS / m.group(1))}"', seite)
    if re.search(r'(src|href)="(?!https://|#|data:)', seite):
        raise SystemExit("Relativer Verweis im Seiteninhalt übrig.")

    css = "\n".join([schriften(), css_ohne_schriften((DOCS / "style.css").read_text(encoding="utf-8")),
                     (ENTWURF / "review.css").read_text(encoding="utf-8")])
    site_js = (DOCS / "katalog.js").read_text(encoding="utf-8")
    review_js = (ENTWURF / "review.js").read_text(encoding="utf-8")
    if "</script" in site_js + review_js or "</style" in css:
        raise SystemExit("Schließendes Tag in eingebettetem Code.")

    leiste = """
<header class="rv-leiste" data-leiste-rv>
  <div class="rv-leiste-innen">
    <p class="rv-titel"><strong>IG4 Ressourcen</strong> <span>Review Runde 5</span></p>
    <div class="rv-gruppe" role="group" aria-label="Breite">
      <button type="button" data-ui="breite" data-wert="mobil" aria-pressed="false">Mobil</button>
      <button type="button" data-ui="breite" data-wert="tablet" aria-pressed="false">Tablet</button>
      <button type="button" data-ui="breite" data-wert="voll" aria-pressed="true">Voll</button>
    </div>
    <div class="rv-gruppe" role="group" aria-label="Farbmodus der Website">
      <button type="button" data-ui="modus" data-wert="system" aria-pressed="true">System</button>
      <button type="button" data-ui="modus" data-wert="hell" aria-pressed="false">Hell</button>
      <button type="button" data-ui="modus" data-wert="dunkel" aria-pressed="false">Dunkel</button>
    </div>
    <button type="button" class="rv-knopf" data-markieren aria-pressed="false">Stelle markieren <kbd>M</kbd></button>
    <button type="button" class="rv-knopf" data-panel-toggle aria-expanded="false" aria-controls="rv-panel">Feedback</button>
    <p class="rv-modushinweis" data-modushinweis hidden>Klicke auf eine Stelle der Website. Esc bricht ab.</p>
  </div>
</header>"""

    panel = """
<aside class="rv-panel" id="rv-panel" data-panel aria-labelledby="rv-panel-titel">
  <div class="rv-panel-kopf">
    <h2 id="rv-panel-titel">Feedback Runde 5</h2>
    <p class="rv-status" data-speicherstatus role="status"></p>
  </div>
  <p class="rv-hinweis">Je Bauteil steht, was du in Runde 4 gesagt hast und was umgesetzt ist. Wähle „Passt“ oder „Ändern“ und schreib dazu, was anders werden soll. Die Website reagiert wie veröffentlicht: Tabs, Leiste, Suche und Taste <kbd>/</kbd> funktionieren.</p>
  <ol class="rv-bauteile" data-bauteile></ol>
  <section class="rv-block" aria-labelledby="rv-m-titel">
    <h3 id="rv-m-titel">Markierte Stellen</h3>
    <p>„Stelle markieren“ oder Taste <kbd>M</kbd>, dann auf ein Element der Website klicken und eine Notiz schreiben.</p>
    <div class="rv-formular" data-markier-formular hidden>
      <p data-markier-ziel></p>
      <label class="visually-hidden" for="rv-markier-text">Notiz zur markierten Stelle</label>
      <textarea id="rv-markier-text" rows="3" placeholder="Was soll sich hier ändern?"></textarea>
      <div class="rv-zeile">
        <button type="button" class="rv-primar" data-markier-speichern>Speichern</button>
        <button type="button" class="rv-sekundar" data-markier-abbrechen>Abbrechen</button>
      </div>
    </div>
    <ul class="rv-markierungen" data-markierungen></ul>
  </section>
  <section class="rv-block rv-export" aria-labelledby="rv-e-titel">
    <h3 id="rv-e-titel">Zusammenfassung</h3>
    <p>Alles Eingetragene als Text, zum Beispiel für den Chat.</p>
    <div class="rv-zeile"><button type="button" class="rv-sekundar" data-export>Als Text kopieren</button></div>
    <details data-export-details><summary>Text anzeigen</summary>
      <label class="visually-hidden" for="rv-export-text">Feedback als Text</label>
      <textarea id="rv-export-text" readonly data-export-text></textarea>
    </details>
  </section>
</aside>"""

    inhalt = f"""<title>IG4 Design-Review</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
{css}
</style>
<div class="rv" data-rv lang="de">
{leiste}
<div class="rv-arbeit">
  <div class="rv-buehne" data-buehne data-breite="voll">
    <div class="rv-rahmen">
{seite}
    </div>
  </div>
</div>
{panel}
</div>
<script type="application/json" id="vorrunde">{vorrunde()}</script>
<script>
{site_js}
</script>
<script>
{review_js}
</script>
"""
    AUSGABE.mkdir(parents=True, exist_ok=True)
    (AUSGABE / "ig4-design-review.html").write_text(inhalt, encoding="utf-8")
    lokal = ('<!doctype html><html lang="de"><head><meta charset="utf-8">'
             '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"></head><body>'
             f"{inhalt}</body></html>")
    (AUSGABE / "ig4-design-review-lokal.html").write_text(lokal, encoding="utf-8")
    print(f"Review-Seite: {len(inhalt.encode()) / 1024:.0f} KB. {bericht}")


if __name__ == "__main__":
    main()
