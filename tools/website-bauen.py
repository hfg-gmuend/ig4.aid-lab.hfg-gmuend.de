#!/usr/bin/env python3
"""Build a self-contained HTML catalogue from the workshop's public sources."""
from html import escape
from pathlib import Path
import re
from urllib.parse import urlsplit, urlunsplit

tools_dir = Path(__file__).resolve().parent
root = tools_dir.parent
source = root / "data" / "Quellen.md"
output = root / "docs" / "index.html"
link_pattern = re.compile(r"\[([^\]]+)\]\((https?://[^\s)]+)\)")
links_by_url = {}

def normalize(url):
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path.rstrip("/"), parts.query, parts.fragment))

def public_links(text):
    return [
        (label, url) for label, url in link_pattern.findall(text)
        if not (urlsplit(url).hostname or "").endswith("slack.com")
    ]

def hyperlink(label, url):
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'

sections = {}
section = None
catalog = False
for line in source.read_text().splitlines():
    if line == "## Katalog":
        catalog = True
    elif catalog and line.startswith("### "):
        section = line.removeprefix("### ")
        sections[section] = []
    elif section and line.startswith("| ["):
        cells = line.strip("|").split("|", 1)
        if len(cells) != 2:
            continue
        visible_links = []
        for label, url in public_links(cells[0]):
            canonical = normalize(url)
            if canonical in links_by_url:
                continue
            links_by_url[canonical] = (label, url)
            visible_links.append(hyperlink(label, url))
        if not visible_links:
            continue
        note = link_pattern.sub(lambda match: match.group(1), cells[1]).strip().replace("**", "")
        sections[section].append(('<span class="divider" aria-hidden="true"> · </span>'.join(visible_links), escape(note)))

def feature(url, label, note):
    return (url, label, note)

tasks = [
    ("A", "Material ordnen", [
        feature("https://github.com/shub-rajput/design-superskills", "Design Superskills", "Referenzen aufbereiten, Beobachtungen verdichten und Figma-Stände ordnen."),
        feature("https://developers.figma.com/docs/figma-mcp-server/", "Figma MCP", "Entwurfsstand auslesen und bearbeitbare Arbeitsschritte am Board vorbereiten.")
    ]),
    ("B", "Dokumentation vorbereiten", [
        feature("https://herdr.dev/core/", "Herdr Core", "Zwei begrenzte Arbeiten parallel führen und einen Befund gezielt zurückgeben."),
        feature("https://storybook.js.org/docs/10/ai/mcp/overview", "Storybook MCP", "Zustände zeigen und einen Ablauf am gleichen Stand wiederholen.")
    ]),
    ("C", "Motion und Medien ausgeben", [
        feature("https://kestra.io/docs/how-to-guides/pause-resume", "Kestra", "Vorbereitete Medien in einem wiederholbaren Ablauf zusammenführen."),
        feature("https://hyperframes.heygen.com/guides/rendering", "HyperFrames", "Aus Bildern und Clips einen bearbeitbaren Videoentwurf rendern.")
    ])
]

blocks = []
for letter, title, entries in tasks:
    items = []
    for url, label, note in entries:
        _, target = links_by_url.get(normalize(url), (label, url))
        items.append(f"<li>{hyperlink(label, target)}<p>{escape(note)}</p></li>")
    blocks.append(f'<section class="task" id="{letter.lower()}"><h2>{escape(title)}</h2><ul>{"".join(items)}</ul></section>')

catalog_sections = []
catalog_nav = []
for i, (title, items) in enumerate(sections.items(), start=1):
    if not items:
        continue
    anchor = f"quellen-{i}"
    label = escape(title)
    catalog_nav.append(f'<a href="#{anchor}">{label}</a>')
    rows = "".join(f"<li>{urls}<p>{note}</p></li>" for urls, note in items)
    catalog_sections.append(f'<section class="collection" id="{anchor}"><h3>{label}</h3><ul>{rows}</ul></section>')

template = (tools_dir / "vorlage.html").read_text()
output.write_text(
    template.replace("@AUFGABEN@", "".join(blocks))
    .replace("@KATALOGNAVIGATION@", "".join(catalog_nav))
    .replace("@KATALOG@", "".join(catalog_sections))
)
print(f"{len(links_by_url)} öffentliche Kataloglinks in {len(catalog_sections)} Abschnitten.")
