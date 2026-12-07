{
  "use strict";
  // Runde 3: Bauteile mit Rons Feedback aus Runde 2 (aus #vorrunde) und der Umsetzung.
  // vor: IDs aus runde2-bauteile, marken: IDs aus runde2-markierungen.
  const BAUTEILE = [
    { id: "gesamt", titel: "Gesamteindruck", ziel: ".kopf", vor: ["gesamt", "sonstiges"], umsetzung: "Charakter unverändert. Alle offenen Punkte aus Runde 2 und deine fünf markierten Stellen sind umgesetzt, Details je Bauteil. Was in Runde 2 passte (Ansichten, Seitenindex, Typografie, Farbe, Bewegung), ist gleich geblieben." },
    { id: "leiste", titel: "Schwebende Leiste", ziel: ".leiste", vor: ["leiste"], marken: ["5clpuvf400kerw4hadb7"], umsetzung: "Ganz rund wie die Tabs. Icons und Beschriftung sind neutral. Aktiv ist eine helle Pille wie bei den Tabs, nur die aktive Station leuchtet leicht in ihrer Farbe. Alle Ziele sind gleich breit, „Inhalt“ quillt nicht mehr auf." },
    { id: "suche", titel: "Suche und Filter", ziel: ".suche", vor: ["suche"], umsetzung: "Suchfeld, Tastenhinweis, Leeren-Knopf und Herkunftsfilter sind rund wie die Tabs. Das Verhalten beim Tippen ist unverändert." },
    { id: "mobil", titel: "Mobilansicht", ziel: ".kopf", breite: "mobil", vor: ["mobil"], marken: ["5clpuvf400kerw4hadb7"], umsetzung: "Tabs, Suche und Leiste nutzen die Breite und stehen 12 px vom Rand. Die Tabs teilen sich die Breite, die Leiste hat fünf gleich breite Ziele. Die drei Stationen stehen in den Einstiegen als Zeilen untereinander." },
    { id: "scrollen", titel: "Weiches Scrollen und Sprungziele", ziel: ".seitenindex", breite: "voll", vor: ["katalogkopf"], marken: ["mkrc6s6cn3rn8s7tejii", "lc0l07yunf1q1yqpwqba"], umsetzung: "Alle Sprünge scrollen weich: Seitenindex, Leiste, Inhalt, Tags, Vertiefungen und Tabs, jetzt auch hier im Artefakt. Der Review-Fassung fehlte bisher die Regel dafür. Katalogbereiche und Stationen landen auf derselben Linie, 88 px unter der Oberkante, auch die letzte Station. Mit „Bewegung reduzieren“ im System springt die Seite weiterhin direkt." },
    { id: "icons", titel: "Favicons und Farbe", ziel: "#bereich-methoden-forschung-und-kritik", vor: ["icons", "eintrag"], umsetzung: "Wie bei der Referenz sitzt jedes Favicon in einem Kreis in seiner Farbe. Ein Skript misst jedes Icon und wählt die Darstellung: 17 mit eigener Fläche, 10 füllend, 5 als weiße Glyphe auf der Markenfarbe, 7 schwarz auf Weiß oder weiß auf Dunkelgrau je nach Modus (GitHub, Wokwi, Kestra …), 9 auf Weiß, 3 auf Dunkel. Wokwi und drei weitere SVGs schalteten im Dunkelmodus auf Weiß und verschwanden auf dem hellen Kreis. Das ist behoben." },
    { id: "einstiege", titel: "Vertiefungen in den Einstiegen", ziel: "#material-ordnen .deeper", vor: ["einstiege"], marken: ["ki6devcg0f5vw6bkokr7"], umsetzung: "Die Beschreibung steht in einer eigenen Spalte mit begrenzter Zeilenlänge. „Im Katalog“ steht rechts auf Höhe des Titels. Text und Verweis laufen nicht mehr ineinander." },
    { id: "wege", titel: "Drei Stationen auf einen Blick (neu)", ziel: ".wege", vor: [], umsetzung: "Neu oben in den Einstiegen: die drei Stationen mit Kachel und den Werkzeugen der Vorführung, ein Klick scrollt zur Station. Für das Ende der Stunde öffnet index.html#einstiege mit Tabs und allen drei Wegen im Bild, auch bei 1280 × 720." },
    { id: "leer", titel: "Keine Treffer", ziel: "[data-leer]", aktion: "leer", vor: [], marken: ["77h6znobmvohouyopo33"], umsetzung: "Statt des Satzes eine kleine Zeichnung in den Farben der Seite: leere Katalogzeilen und eine Lupe mit ratlosem Gesicht, die sich langsam bewegt. Darunter „Suche zurücksetzen“. Für Screenreader steht der Satz weiter da, die Leiste meldet „Keine Treffer“." },
    { id: "fuss", titel: "Fußzeile", ziel: "#fuss", vor: ["fuss", "hfg"], umsetzung: "Deutlich mehr Abstand zwischen den Zeilen (18 statt 6 px). „Workflow-Werkstatt“ und der doppelte HfG-Link sind raus: Studiengang, Labor und HfG stehen in einer Zeile, darunter Impressum und Datenschutz, dann die Lizenzen. Die HfG-Rubrik bleibt von der Website genommen." },
    { id: "sonstiges", titel: "Sonstiges und Wünsche", ziel: null, ohneWahl: true, vor: [], umsetzung: "" },
  ];
  const WAHL = [["passt", "Passt"], ["aendern", "Ändern"], ["offen", "Offen"]];
  const SAMMLUNG = "runde3-bauteile";
  const MARKIERUNGEN = "runde3-markierungen";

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
  try { Object.assign(ui, JSON.parse(localStorage.getItem("ig4-review3-ui") || "{}")); } catch (e) {}

  function anwenden() {
    buehne.dataset.breite = ui.breite;
    if (ui.modus === "system") site.removeAttribute("data-theme");
    else site.setAttribute("data-theme", ui.modus === "hell" ? "light" : "dark");
    for (const b of $$("[data-ui]")) b.setAttribute("aria-pressed", String(ui[b.dataset.ui] === b.dataset.wert));
    try { localStorage.setItem("ig4-review3-ui", JSON.stringify(ui)); } catch (e) {}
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
    lesen() { try { return JSON.parse(localStorage.getItem("ig4-review3-feedback") || "{}"); } catch (e) { return {}; } },
    schreiben(d) { try { localStorage.setItem("ig4-review3-feedback", JSON.stringify(d)); return true; } catch (e) { return false; } },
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
      d.append(element("summary", null, "Dein Feedback aus Runde 2"));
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
    const zeilen = ["# IG4 Design-Review · Runde 3", ""];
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
