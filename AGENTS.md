# Arbeitsregeln für die IG4-Ressourcenwebsite

- Lies [Briefing.md](Briefing.md), [README.md](README.md) und auf Rons Rechner die lokalen [Installationsregeln](.intern/Installationen.md). Ron vergibt den Auftrag und entscheidet in dieser Sitzung über die Freigabe.
- Arbeite im separaten Website-Repository. Nutze die Markdown-Quellen und den strukturierten Index in `data/`. Führe den leichten statischen Build weiter und halte die Ausgabe unter `docs/`.
- Im veröffentlichten Ordner stehen ausschließlich für Studierende bestimmte Inhalte und öffentliche Links. Interne Vorgaben, technische Proben, Originalrecherche und Credentials gehören außerhalb von `docs/`.
- Recherchiere erforderliche Paketnamen oder Installationswege in den aktuellen Originalquellen und besprich Setup-Konflikte und Umfangsänderungen mit Ron. Die vorhandene Vorschau braucht keine npm- oder pip-Pakete.
- Repo, Push, Pages-Einstellungen, Domain und Veröffentlichung behandelst du im ausdrücklich freigegebenen Umfang deiner späteren Sitzung.

## Einstieg für neue Sitzungen (Stand 7. Dezember 2026)

- Die Seite ist veröffentlicht: https://ig4.aid-lab.hfg-gmuend.de/ aus `main`, Ordner `/docs`. Gearbeitet wird auf `ig4/d-ressourcenwebsite`.
- Lies [KONTEXT.md](KONTEXT.md): Datenmodell, Logo-Ablauf, Gestaltungsentscheidungen und technische Fallstricke.
- Auf Rons Rechner zusätzlich `.intern/Kontext.md` (Feedbackrunden, Review-Artefakt, Entscheidungen) und `.intern/Uebergabe.md` (letzter Stand, offene Punkte) lesen.
- Gestaltungsfeedback gibt Ron im privaten Review-Artefakt. Vor Änderungen das Feedback der aktuellen Runde lesen und unter `.intern/feedback-runde-N/` sichern.
- Nach jeder Änderung `website-bauen.py` und `website-pruefen.py` ausführen und eine Sichtprüfung machen. Danach `.intern/Uebergabe.md` und gegebenenfalls `KONTEXT.md` fortschreiben.
