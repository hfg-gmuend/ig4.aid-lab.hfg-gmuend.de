#!/usr/bin/env python3
"""Führt die Belegstellen mit `datei: Quellen.md` im Ressourcenindex nach.

Nach jeder Änderung an data/Quellen.md verschieben sich Zeilen. Das Skript setzt
Abschnitt, Zeile und Linktext neu und lässt alle anderen Belegstellen unverändert.
Ohne --schreiben zeigt es nur an, was sich ändern würde.
"""
import sys

from quellenbasis import alle_links, canonical, index_nach_url, lies_index, schreibe_index

DATEI = "Quellen.md"


def main():
    schreiben = "--schreiben" in sys.argv[1:]
    daten = lies_index()
    nach_url = index_nach_url(daten)

    neu = {}
    fehlend = []
    for fund in alle_links():
        key = canonical(fund["url"])
        if key not in nach_url:
            fehlend.append(fund)
            continue
        neu.setdefault(key, []).append(
            {"datei": DATEI, "abschnitt": fund["abschnitt"], "zeile": fund["zeile"], "linktext": fund["linktext"]}
        )

    if fehlend:
        for fund in fehlend:
            print(f"Nicht im Index: Zeile {fund['zeile']} {fund['linktext']} <{fund['url']}>", file=sys.stderr)
        print("Bitte zuerst einen Indexeintrag mit Titel, URL, Plattform und Belegstelle anlegen.", file=sys.stderr)
        return 1

    geaendert = 0
    for eintrag in daten["ressourcen"]:
        alt = eintrag["belegstellen"]
        quelle = neu.get(canonical(eintrag["url"]), [])
        positionen = [i for i, b in enumerate(alt) if b["datei"] == DATEI]
        uebrige = [b for b in alt if b["datei"] != DATEI]
        einfuegen = positionen[0] if positionen else len(uebrige)
        ergebnis = uebrige[:einfuegen] + quelle + uebrige[einfuegen:]
        if ergebnis != alt:
            geaendert += 1
            if not schreiben:
                vorher = [(b["abschnitt"], b["zeile"]) for b in alt if b["datei"] == DATEI]
                nachher = [(b["abschnitt"], b["zeile"]) for b in quelle]
                print(f"{eintrag['titel']}: {vorher} -> {nachher}")
            eintrag["belegstellen"] = ergebnis

    if schreiben and geaendert:
        schreibe_index(daten)
    gesamt = sum(len(e["belegstellen"]) for e in daten["ressourcen"])
    modus = "geschrieben" if schreiben else "Vorschau, mit --schreiben übernehmen"
    print(f"{geaendert} Indexeinträge angepasst ({modus}). {gesamt} Belegstellen insgesamt.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
