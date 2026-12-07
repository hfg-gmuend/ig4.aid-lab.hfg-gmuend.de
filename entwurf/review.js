{
  "use strict";
  // Runde 4: Bauteile mit Rons Feedback aus Runde 3 (aus #vorrunde) und der Umsetzung.
  // vor: IDs aus runde3-bauteile, marken: IDs aus runde3-markierungen.
  const BAUTEILE = [
    { id: "gesamt", titel: "Gesamteindruck", ziel: ".kopf", vor: ["gesamt"], umsetzung: "Alle offenen Punkte aus Runde 3 und beide markierten Stellen sind umgesetzt. Was passte (Leiste, Mobil, Scrollen, Vertiefungen), ist unverändert." },
    { id: "marke", titel: "AI+D-Logo im Kopf (neu)", ziel: ".kopf", vor: [], marken: ["872qngfz135hngcxi879"], umsetzung: "Statt des generischen Zeichens steht das Logo des AI+D Lab, unverändert von aid-lab.hfg-gmuend.de übernommen. Es ist einfarbig und folgt dem Farbmodus: Tinte im Hellen, Weiß im Dunkeln. Ein eigenes SVG der HfG hat die Gamedesign-Seite nicht, sie nutzt eine Textmarke." },
    { id: "suche", titel: "Suche mit Filterknopf und Vorschlägen", ziel: ".suche-zeile", aktion: "vorschlaege", vor: ["suche"], umsetzung: "Rechts neben der Suche sitzt ein runder Filterknopf wie in deinem Bild. Ein Klick darauf oder ins leere Suchfeld öffnet ein Feld mit Herkunft und häufigen Begriffen. Begriffe stehen dort nur mit mindestens zwei Treffern, etwa Figma, Kestra, MCP, Skill, Blender und 3D. Weil die Suche oben schwebt, sind die Filter so jederzeit erreichbar. Beim Tippen verschwindet das Feld, Esc schließt es. Ist ein Filter aktiv, zeigt der Knopf einen Punkt. Die Herkunft-Chips unter der Suche bleiben." },
    { id: "icons", titel: "Logos von svgl.app und Größen", ziel: "#bereich-praxis-und-community", vor: ["icons"], umsetzung: "Reihenfolge wie gewünscht: zuerst ein SVG von svgl.app (16 Hosts, etwa GitHub, X, Instagram, Reddit, YouTube, Figma, Storybook, Playwright, Remotion, n8n), sonst das Favicon (38), sonst ein Platzhalter (3). Das Skript misst jetzt jede Glyphe und skaliert sie auf dieselbe Größe im Kreis. Reddit und Instagram sind nicht mehr zu groß. Farbige Glyphen stehen wie Heroku in der Referenz auf ihrer Markenfarbe, bei hellen Marken wie GoCardless mit dunkler Glyphe." },
    { id: "texte", titel: "Beschreibungen pstack und tstack", ziel: "#quelle-pstack", vor: [], marken: ["5gzo1ehbkyzl606gl353"], umsetzung: "Der Satz stammte aus dem Slack-Quellencheck: Dort waren nur die Kurznamen genannt, und die Recherche hatte ihre Zuordnungsvermutung in die Notiz geschrieben. Jetzt beschreiben die Notizen die Pakete selbst, belegt durch plugin.json und README. Der Hinweis auf die Zuordnung steht nur noch intern in Quellen.md." },
    { id: "neu", titel: "Squint, Mobbin und Monid (neu)", ziel: "#quelle-squint", vor: [], umsetzung: "Alle drei stehen unter Werkzeugdokumentation, geprüft auf Startseite, MCP-Seite und Preisen. Squint und Mobbin stehen bei Paper, Monid bei Composio. Kosten und Grenzen stehen dabei: Mobbin-MCP nur in Pro und Team, Monid zahlt pro Aufruf." },
    { id: "leer", titel: "Keine Treffer", ziel: "[data-leer]", aktion: "leer", vor: ["leer"], umsetzung: "Die Lupe ist jetzt das Lucide-Icon „search“ ohne Gesicht. Die blassen Katalogzeilen und die langsame Bewegung bleiben." },
    { id: "wege", titel: "Wegweiser beim Überfahren", ziel: ".wege", vor: ["wege"], umsetzung: "Beim Überfahren wird die Karte leicht abgedunkelt und in ihrer Stationsfarbe getönt. Dazu gibt es ein schwächeres Leuchten in derselben Farbe." },
    { id: "leuchten", titel: "Leuchten der aktiven Station", ziel: ".leiste", vor: ["fuss"], umsetzung: "Deine Notiz unter „Fußzeile“ habe ich auf die Leiste bezogen, die dort über der Fußzeile schwebt. Die aktive Station ist jetzt eine neutrale Pille mit weißem Icon im Dunkeln und nur noch einem schwachen Leuchten. Der grüne Statuspunkt in der Fußzeile leuchtet ebenfalls schwächer." },
    { id: "sonstiges", titel: "Sonstiges und Wünsche", ziel: null, ohneWahl: true, vor: [], umsetzung: "" },
  ];
  const WAHL = [["passt", "Passt"], ["aendern", "Ändern"], ["offen", "Offen"]];
  const SAMMLUNG = "runde4-bauteile";
  const MARKIERUNGEN = "runde4-markierungen";

  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const site = $(".site");
  const buehne = $("[data-buehne]");
  const leiste = $("[data-leiste-rv]");
  const panel = $("[data-panel]");
  const statusEl = $("[data-speicherstatus]");
  const hinweisEl = $("[data-modushinweis]");
  let vorrunde = { bauteile: {}, markierungen: {} };
  try { vorrunde = JSON.parse($("#vorrunde").textContent); } catch (e) {}

  // ── Ansicht: Breite und Farbmodus ────────────────────
  const ui = { breite: "voll", modus: "system" };
  try { Object.assign(ui, JSON.parse(localStorage.getItem("ig4-review4-ui") || "{}")); } catch (e) {}

  function anwenden() {
    buehne.dataset.breite = ui.breite;
    if (ui.modus === "system") site.removeAttribute("data-theme");
    else site.setAttribute("data-theme", ui.modus === "hell" ? "light" : "dark");
    for (const b of $$("[data-ui]")) b.setAttribute("aria-pressed", String(ui[b.dataset.ui] === b.dataset.wert));
    try { localStorage.setItem("ig4-review4-ui", JSON.stringify(ui)); } catch (e) {}
  }
  for (const b of $$("[data-ui]")) b.addEventListener("click", () => { ui[b.dataset.ui] = b.dataset.wert; anwenden(); });

  // Auf dem Telefon scrollt die Leiste mit; dann braucht die Website keinen Versatz.
  const fest = () => getComputedStyle(leiste).position === "sticky";
  const leisteHoehe = () => document.documentElement.style.setProperty("--rv-leiste", `${fest() ? leiste.offsetHeight : 0}px`);
  new ResizeObserver(leisteHoehe).observe(leiste);
  leisteHoehe();

  const panelKnopf = $("[data-panel-toggle]");
  const schmal = window.matchMedia("(max-width: 1179px)");
  function panelSetzen(offen) { panel.hidden = !offen; panelKnopf.setAttribute("aria-expanded", String(offen)); }
  panelKnopf.addEventListener("click", () => panelSetzen(panel.hidden));
  panelSetzen(!schmal.matches);
  schmal.addEventListener("change", () => panelSetzen(!schmal.matches));

  function zeigen(selektor, kontext = {}) {
    let anders = false;
    for (const k of ["breite", "modus"]) if (kontext[k] && ui[k] !== kontext[k]) { ui[k] = kontext[k]; anders = true; }
    if (anders) anwenden();
    const el = selektor && $(selektor, site);
    if (!el) return false;
    // Liegt das Ziel in der anderen Ansicht, schaltet die Website selbst um.
    const ansicht = el.closest("[data-ansicht]");
    if (ansicht && ansicht.hidden) location.hash = ansicht.id;
    if (schmal.matches) panelSetzen(false);
    requestAnimationFrame(() => requestAnimationFrame(() => {
      const versatz = fest() ? leiste.offsetHeight : 0;
      const sanft = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      window.scrollTo({ top: Math.max(0, window.scrollY + el.getBoundingClientRect().top - versatz - 80), behavior: sanft ? "smooth" : "instant" });
      el.classList.remove("rv-blitz");
      void el.offsetWidth;
      el.classList.add("rv-blitz");
      setTimeout(() => el.classList.remove("rv-blitz"), 1700);
    }));
    return true;
  }

  // ── Speicher: Artefakt-Datenbank, sonst lokal ───────
  const lokal = {
    lesen() { try { return JSON.parse(localStorage.getItem("ig4-review4-feedback") || "{}"); } catch (e) { return {}; } },
    schreiben(d) { try { localStorage.setItem("ig4-review4-feedback", JSON.stringify(d)); return true; } catch (e) { return false; } },
  };
  let db = null;
  const daten = { bauteile: {}, markierungen: [] };
  const warteschlange = new Map();
  const status = (text, art = "") => { statusEl.textContent = text; statusEl.dataset.art = art; };

  async function speichereBauteil(id) {
    const b = BAUTEILE.find((x) => x.id === id);
    const wert = { titel: b.titel, wahl: daten.bauteile[id]?.wahl || "offen", notiz: daten.bauteile[id]?.notiz || "", aktualisiert: new Date().toISOString() };
    if (!db) {
      const l = lokal.lesen(); l.bauteile = { ...(l.bauteile || {}), [id]: wert };
      const ok = lokal.schreiben(l);
      status(ok ? "Lokal in diesem Browser gespeichert" : "Speichern nicht möglich, bitte Text kopieren", ok ? "ok" : "fehler");
      return;
    }
    const vorher = warteschlange.get(id) || Promise.resolve();
    const jetzt = vorher.then(() => db.doc(`${SAMMLUNG}/${id}`).set(wert)).then(
      () => status("Gespeichert, Claude kann es lesen", "ok"),
      (e) => status(`Nicht gespeichert (${e?.code || "Fehler"}). Bitte Text kopieren.`, "fehler"),
    );
    warteschlange.set(id, jetzt);
    status("Speichere …");
  }
  const timer = {};
  const spaeter = (id) => { clearTimeout(timer[id]); timer[id] = setTimeout(() => speichereBauteil(id), 700); };

  // ── Bauteile rendern (Texte aus Runde 2 nur als Text) ─
  const liste = $("[data-bauteile]");
  function element(tag, klasse, text) { const el = document.createElement(tag); if (klasse) el.className = klasse; if (text != null) el.textContent = text; return el; }
  for (const b of BAUTEILE) {
    const li = element("li", "rv-bauteil");
    li.dataset.id = b.id;
    li.dataset.wahl = "offen";
    const kopf = element("div", "rv-bt-kopf");
    const h3 = element("h3", null, b.titel);
    h3.id = `bt-${b.id}`;
    kopf.append(h3);
    if (b.ziel) {
      const z = element("button", "rv-zeigen", "Zeigen");
      z.type = "button";
      z.addEventListener("click", () => {
        if (b.aktion === "vorschlaege") {
          if (location.hash !== "#katalog") location.hash = "katalog";
          setTimeout(() => {
            zeigen(b.ziel, { breite: b.breite });
            const knopf = $("[data-filter-knopf]", site);
            if (knopf.getAttribute("aria-expanded") !== "true") knopf.click();
          }, 120);
          return;
        }
        if (b.aktion === "leer") {
          // Leeren Zustand vorführen: Suchbegriff ohne Treffer eintragen.
          if (location.hash !== "#katalog") location.hash = "katalog";
          const feld = $("#katalogsuche", site);
          feld.value = "qqqxz";
          feld.dispatchEvent(new Event("input", { bubbles: true }));
          setTimeout(() => zeigen(b.ziel, { breite: b.breite }) || status("Stelle nicht gefunden", "fehler"), 180);
          return;
        }
        zeigen(b.ziel, { breite: b.breite }) || status("Stelle nicht gefunden", "fehler");
      });
      kopf.append(z);
    }
    li.append(kopf);
    const notizen = b.vor.map((k) => vorrunde.bauteile?.[k]?.notiz).filter(Boolean);
    for (const k of b.marken || []) if (vorrunde.markierungen?.[k]?.notiz) notizen.push(`Markierte Stelle: ${vorrunde.markierungen[k].notiz}`);
    if (notizen.length) {
      const d = element("details", "rv-runde1");
      d.append(element("summary", null, "Dein Feedback aus Runde 3"));
      for (const n of [...new Set(notizen)]) d.append(element("p", null, n));
      li.append(d);
    }
    if (b.umsetzung) {
      const u = element("p", "rv-umsetzung");
      u.append(element("strong", null, "Umgesetzt: "), document.createTextNode(b.umsetzung));
      li.append(u);
    }
    if (!b.ohneWahl) {
      const fs = element("fieldset", "rv-wahl");
      fs.append(element("legend", null, `Wie passt ${b.titel}?`));
      for (const [w, l] of WAHL) {
        const label = element("label");
        const r = document.createElement("input");
        r.type = "radio"; r.name = `wahl-${b.id}`; r.value = w; r.checked = w === "offen";
        r.addEventListener("change", () => {
          daten.bauteile[b.id] = { ...(daten.bauteile[b.id] || {}), wahl: w };
          li.dataset.wahl = w;
          speichereBauteil(b.id);
        });
        label.append(r, document.createTextNode(l));
        fs.append(label);
      }
      li.append(fs);
    }
    const lab = element("label", "visually-hidden", `Notiz zu ${b.titel}`);
    lab.htmlFor = `notiz-${b.id}`;
    const t = document.createElement("textarea");
    t.id = `notiz-${b.id}`; t.rows = 2;
    t.placeholder = b.ohneWahl ? "Freie Notiz" : "Was passt, was soll sich ändern?";
    t.addEventListener("input", () => { daten.bauteile[b.id] = { ...(daten.bauteile[b.id] || {}), notiz: t.value }; spaeter(b.id); });
    li.append(lab, t);
    liste.append(li);
  }

  function bauteileAnzeigen() {
    for (const li of $$(".rv-bauteil", liste)) {
      const d = daten.bauteile[li.dataset.id] || {};
      const wahl = d.wahl || "offen";
      li.dataset.wahl = wahl;
      const r = $(`input[value="${wahl}"]`, li);
      if (r) r.checked = true;
      const t = $("textarea", li);
      if (document.activeElement !== t && t.value !== (d.notiz || "")) t.value = d.notiz || "";
    }
  }

  // ── Stellen markieren ────────────────────────────────
  const markierKnopf = $("[data-markieren]");
  const formular = $("[data-markier-formular]");
  const formZiel = $("[data-markier-ziel]");
  const formText = $("#rv-markier-text");
  let markiermodus = false;
  let gewaehlt = null;
  let hoverEl = null;
  function modusSetzen(an) {
    markiermodus = an;
    markierKnopf.setAttribute("aria-pressed", String(an));
    buehne.classList.toggle("markiermodus", an);
    hinweisEl.hidden = !an;
    if (!an && hoverEl) { hoverEl.removeAttribute("data-rv-hover"); hoverEl = null; }
  }
  markierKnopf.addEventListener("click", () => modusSetzen(!markiermodus));
  buehne.addEventListener("pointerover", (e) => {
    if (!markiermodus) return;
    if (hoverEl) hoverEl.removeAttribute("data-rv-hover");
    hoverEl = e.target.closest("svg") || e.target;
    hoverEl.setAttribute("data-rv-hover", "");
  });
  const ARTEN = { A: "Link", BUTTON: "Schaltfläche", INPUT: "Eingabefeld", H1: "Überschrift", H2: "Überschrift", H3: "Überschrift", H4: "Titel", P: "Absatz", LI: "Listeneintrag", UL: "Liste", NAV: "Navigation", SECTION: "Bereich", HEADER: "Kopf", FOOTER: "Fußzeile", SPAN: "Element", IMG: "Bild", svg: "Icon", SVG: "Icon", ARTICLE: "Station", DIV: "Block", KBD: "Tastenhinweis", MAIN: "Hauptbereich" };
  const kurz = (t, n = 70) => { const s = (t || "").replace(/\s+/g, " ").trim(); return s.length > n ? `${s.slice(0, n - 1)}…` : s; };
  function selektorVon(el) {
    const teile = [];
    let n = el;
    while (n && n !== site) {
      if (n.id) { teile.unshift(`#${CSS.escape(n.id)}`); break; }
      const tag = n.tagName.toLowerCase();
      let i = 1;
      let s = n;
      while ((s = s.previousElementSibling)) if (s.tagName === n.tagName) i += 1;
      teile.unshift(`${tag}:nth-of-type(${i})`);
      n = n.parentElement;
    }
    return teile.join(" > ");
  }
  function beschreibung(el) {
    const art = ARTEN[el.tagName] || "Element";
    const text = kurz(el.textContent || el.getAttribute?.("alt") || "", 50);
    const rahmen = el.closest(".entry, .karte, .deeper li, .task, .collection, .kopf, .suche, .herkunft, .seitenindex, .leiste, .fuss");
    let wo = "";
    if (rahmen && rahmen !== el) {
      const titel = rahmen.querySelector(".entry-title, .karte a, h3, h1");
      wo = titel ? ` in „${kurz(titel.textContent, 40)}“` : rahmen.classList.contains("leiste") ? " in der Leiste" : "";
    }
    const ansicht = el.closest("[data-ansicht]")?.dataset.ansicht;
    return `${art}${text ? ` „${text}“` : ""}${wo}${ansicht ? ` (${ansicht === "einstiege" ? "Einstiege" : "Katalog"})` : ""}`;
  }
  buehne.addEventListener("click", (e) => {
    if (!markiermodus) return;
    e.preventDefault();
    e.stopPropagation();
    const el = e.target.closest("svg") || e.target;
    gewaehlt = { selektor: selektorVon(el), beschreibung: beschreibung(el), auszug: kurz(el.textContent, 120) };
    modusSetzen(false);
    formZiel.textContent = `${gewaehlt.beschreibung} · ${ui.breite}, ${ui.modus}`;
    formular.hidden = false;
    formText.value = "";
    if (schmal.matches) panelSetzen(true);
    formular.scrollIntoView({ block: "nearest" });
    formText.focus();
  }, true);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && markiermodus) { modusSetzen(false); return; }
    if (e.target.closest("input, textarea, select, [contenteditable]") || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === "m" || e.key === "M") modusSetzen(!markiermodus);
  });
  $("[data-markier-abbrechen]").addEventListener("click", () => { formular.hidden = true; gewaehlt = null; });
  $("[data-markier-speichern]").addEventListener("click", async () => {
    if (!gewaehlt || !formText.value.trim()) { formText.focus(); return; }
    const eintrag = { ...gewaehlt, notiz: formText.value.trim(), breite: ui.breite, modus: ui.modus, erstellt: new Date().toISOString() };
    formular.hidden = true;
    gewaehlt = null;
    if (db) {
      status("Speichere …");
      try { await db.collection(MARKIERUNGEN).add(eintrag); status("Gespeichert, Claude kann es lesen", "ok"); }
      catch (err) { status(`Nicht gespeichert (${err?.code || "Fehler"}). Bitte Text kopieren.`, "fehler"); }
    } else {
      eintrag.id = `m${Date.now()}`;
      daten.markierungen.push(eintrag);
      const l = lokal.lesen(); l.markierungen = daten.markierungen;
      status(lokal.schreiben(l) ? "Lokal in diesem Browser gespeichert" : "Speichern nicht möglich, bitte Text kopieren", "ok");
      markierungenAnzeigen();
    }
  });
  const mListe = $("[data-markierungen]");
  function markierungenAnzeigen() {
    const sortiert = [...daten.markierungen].sort((a, b) => String(a.erstellt).localeCompare(String(b.erstellt)));
    mListe.replaceChildren();
    if (!sortiert.length) mListe.append(element("li", "rv-leer", "Noch keine markierten Stellen."));
    for (const m of sortiert) {
      const li = element("li");
      li.append(element("p", "rv-m-ziel", `${m.beschreibung} · ${m.breite}, ${m.modus}`), element("p", "rv-m-text", m.notiz));
      const zeile = element("div", "rv-zeile");
      const z = element("button", "rv-zeigen", "Zeigen"); z.type = "button";
      z.addEventListener("click", () => zeigen(m.selektor, { breite: m.breite, modus: m.modus }) || status("Stelle nicht mehr gefunden", "fehler"));
      const d = element("button", "rv-zeigen", "Löschen"); d.type = "button";
      d.addEventListener("click", async () => {
        if (db) { try { await db.doc(`${MARKIERUNGEN}/${m.id}`).delete(); } catch (err) { status("Löschen nicht möglich", "fehler"); } }
        else { daten.markierungen = daten.markierungen.filter((x) => x.id !== m.id); const l = lokal.lesen(); l.markierungen = daten.markierungen; lokal.schreiben(l); markierungenAnzeigen(); }
      });
      zeile.append(z, d);
      li.append(zeile);
      mListe.append(li);
    }
  }

  // ── Export als Text ──────────────────────────────────
  function exportText() {
    const zeilen = ["# IG4 Design-Review · Runde 4", ""];
    for (const b of BAUTEILE) {
      const d = daten.bauteile[b.id] || {};
      if (!d.notiz && (!d.wahl || d.wahl === "offen")) continue;
      zeilen.push(`## ${b.titel}${b.ohneWahl ? "" : ` · ${d.wahl || "offen"}`}`, d.notiz || "", "");
    }
    if (daten.markierungen.length) {
      zeilen.push("## Markierte Stellen");
      for (const m of daten.markierungen) zeilen.push(`- ${m.beschreibung} (${m.breite}, ${m.modus}): ${m.notiz}`);
    }
    return zeilen.join("\n").trim();
  }
  const exportFeld = $("[data-export-text]");
  $("[data-export-details]").addEventListener("toggle", () => { exportFeld.value = exportText(); });
  $("[data-export]").addEventListener("click", async () => {
    exportFeld.value = exportText();
    try { await navigator.clipboard.writeText(exportFeld.value); status("Text kopiert", "ok"); }
    catch (e) { $("[data-export-details]").open = true; exportFeld.select(); status("Bitte den markierten Text kopieren", ""); }
  });

  // ── Start ────────────────────────────────────────────
  anwenden();
  const l = lokal.lesen();
  daten.bauteile = l.bauteile || {};
  daten.markierungen = l.markierungen || [];
  bauteileAnzeigen();
  markierungenAnzeigen();
  status("Lokal in diesem Browser gespeichert");

  if (window.claude && typeof window.claude.use === "function") {
    status("Verbinde …");
    const warten = setTimeout(() => status("Speicher noch nicht erreichbar, Eingaben bleiben lokal", "fehler"), 10000);
    window.claude.use("db").then((namespace) => {
      if (!namespace) { clearTimeout(warten); status("Lokal in diesem Browser gespeichert"); return; }
      db = namespace;
      const vorherLokal = { ...daten.bauteile };
      let erster = true;
      daten.markierungen = [];
      db.collection(SAMMLUNG).onSnapshot((snap) => {
        if (!snap.metadata.fromCache) clearTimeout(warten);
        for (const doc of snap.docs) daten.bauteile[doc.id] = doc.data();
        if (erster && !snap.metadata.fromCache) {
          erster = false;
          const vorhanden = new Set(snap.docs.map((doc) => doc.id));
          for (const [id, wert] of Object.entries(vorherLokal)) {
            if (!vorhanden.has(id) && (wert.notiz || (wert.wahl && wert.wahl !== "offen"))) speichereBauteil(id);
          }
        }
        bauteileAnzeigen();
        status("Verbunden, Claude kann das Feedback lesen", "ok");
      }, (err) => { clearTimeout(warten); status(`Speicher getrennt (${err.code})`, "fehler"); });
      db.collection(MARKIERUNGEN).onSnapshot((snap) => {
        daten.markierungen = snap.docs.map((doc) => ({ id: doc.id, ...doc.data() }));
        markierungenAnzeigen();
      }, () => {});
    }, () => { clearTimeout(warten); status("Lokal in diesem Browser gespeichert"); });
  }
}
