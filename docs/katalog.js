// IG4 Ressourcen: Ansichten, Suche, Filter, schwebende Leiste und Seitenindex.
// Fortschreitende Verbesserung: Ohne Skript stehen Katalog und Einstiege untereinander.
// Sprünge innerhalb der Seite scrollen weich (außer bei „Bewegung reduzieren“) und landen auf derselben Linie.
(() => {
  "use strict";
  const site = document.querySelector("[data-site]");
  if (!site) return;
  const $ = (s, r = site) => r.querySelector(s);
  const $$ = (s, r = site) => Array.from(r.querySelectorAll(s));

  const ansichten = new Map($$("[data-ansicht]").map((el) => [el.dataset.ansicht, el]));
  const tabLinks = $$("[data-ansicht-link]");
  const suche = $("[data-katalogfilter]");
  const input = $("#katalogsuche");
  const leeren = $("[data-leeren]");
  const herkunftBox = $("[data-herkunftsfilter]");
  // Herkunft-Knöpfe gibt es zweimal: unter der Suche und im Vorschlagsfeld. Beide schalten denselben Filter.
  const herkunftKnoepfe = $$("button[data-herkunft]");
  const filterKnopf = $("[data-filter-knopf]");
  const filterPunkt = $("[data-filter-punkt]");
  const vorschlaege = $("[data-vorschlaege]");
  const notiz = $("[data-treffer]");
  const leer = $("[data-leer]");
  const sections = $$(".collection");
  const blatt = $("[data-index-blatt]");
  const blattKnopf = $("[data-index-knopf]");
  const stationLinks = $$("[data-station]");
  const titelBasis = document.title;
  const reduziert = window.matchMedia("(prefers-reduced-motion: reduce)");
  const art = () => (reduziert.matches ? "instant" : "smooth");

  const norm = (text) =>
    text.toLowerCase().replace(/ß/g, "ss").normalize("NFKD").replace(/[̀-ͯ]/g, "");
  const words = (value) => (value || "").split(" ").filter(Boolean);
  const entries = $$(".entry").map((el) => ({
    el,
    text: norm(`${el.textContent} ${el.closest(".collection").querySelector("h3").textContent}`),
    origins: words(el.dataset.herkunft),
  }));
  const total = entries.length;
  const state = { query: "", origin: "", ansicht: "katalog" };

  // ── Ansichten ─────────────────────────────────────────
  const ansichtVon = (el) => el?.closest("[data-ansicht]")?.dataset.ansicht || null;

  function zeigeAnsicht(name) {
    if (!ansichten.has(name)) name = "katalog";
    state.ansicht = name;
    for (const [n, el] of ansichten) el.hidden = n !== name;
    for (const a of tabLinks) {
      if (a.dataset.ansichtLink === name) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    }
    document.title = name === "einstiege" ? `Einstiege · ${titelBasis}` : titelBasis;
    notizSetzen();
    beobachten();
  }

  // Oberkante, an der das Suchfeld zu schweben beginnt
  function suchSchwelle() {
    const sektion = ansichten.get("katalog");
    const natur = sektion.getBoundingClientRect().top + window.scrollY + parseFloat(getComputedStyle(sektion).paddingTop);
    return Math.max(0, natur - (parseFloat(getComputedStyle(suche).top) || 0));
  }

  // ── Suche und Herkunft ───────────────────────────────
  function notizSetzen() {
    if (state.ansicht !== "katalog") { notiz.hidden = true; return; }
    notiz.hidden = false;
    const aktiv = Boolean(state.query.trim() || state.origin);
    const sichtbar = entries.filter((e) => !e.el.hidden).length;
    notiz.textContent = !aktiv ? `${total} Einträge` : sichtbar ? `${sichtbar} von ${total} Einträgen` : "Keine Treffer";
  }

  function apply(halten = true) {
    const terms = norm(state.query).split(/\s+/).filter(Boolean);
    let shown = 0;
    for (const entry of entries) {
      const visible = (!state.origin || entry.origins.includes(state.origin)) && terms.every((t) => entry.text.includes(t));
      entry.el.hidden = !visible;
      if (visible) shown += 1;
    }
    for (const section of sections) section.hidden = !section.querySelector(".entry:not([hidden])");
    leer.hidden = shown > 0;
    for (const b of herkunftKnoepfe) b.setAttribute("aria-pressed", String(b.dataset.herkunft === state.origin));
    leeren.hidden = !state.query;
    filterPunkt.hidden = !state.origin;
    if (state.query) suche.dataset.gefuellt = "";
    else delete suche.dataset.gefuellt;
    notizSetzen();
    // Stabil: War die Liste schon gescrollt, beginnen die Treffer direkt unter dem schwebenden Suchfeld.
    if (!halten || state.ansicht !== "katalog") return;
    const schwelle = suchSchwelle();
    // Läuft noch das weiche Scrollen zur Suche, landet die Liste trotzdem direkt unter dem Suchfeld.
    if (window.scrollY > schwelle || performance.now() - suchStart < 1200) window.scrollTo({ top: schwelle, behavior: "instant" });
  }

  function zuruecksetzen(halten = true) {
    state.query = "";
    state.origin = "";
    input.value = "";
    apply(halten);
  }

  // ── Vorschlagsfeld: Herkunft und häufige Begriffe, erreichbar über die schwebende Suche ──
  function vorschlaegeAuf() {
    if (!vorschlaege.hidden) return;
    vorschlaege.hidden = false;
    filterKnopf.setAttribute("aria-expanded", "true");
    input.setAttribute("aria-expanded", "true");
  }
  function vorschlaegeZu(fokusZurueck) {
    if (vorschlaege.hidden) return;
    vorschlaege.hidden = true;
    filterKnopf.setAttribute("aria-expanded", "false");
    input.setAttribute("aria-expanded", "false");
    if (fokusZurueck) fokusZurueck.focus({ preventScroll: true });
  }
  filterKnopf.addEventListener("click", () => (vorschlaege.hidden ? vorschlaegeAuf() : vorschlaegeZu()));
  // Beim ersten Klick ins leere Feld erscheinen die Vorschläge, beim Tippen verschwinden sie.
  input.addEventListener("focus", () => { if (!input.value) vorschlaegeAuf(); });
  input.addEventListener("click", () => { if (!input.value) vorschlaegeAuf(); });
  for (const b of $$("[data-begriff]", vorschlaege)) {
    b.addEventListener("click", () => {
      input.value = b.dataset.begriff;
      state.query = input.value;
      vorschlaegeZu();
      apply();
      input.focus({ preventScroll: true });
    });
  }
  suche.addEventListener("focusout", (event) => {
    if (!suche.contains(event.relatedTarget)) vorschlaegeZu();
  });
  document.addEventListener("pointerdown", (event) => {
    if (!vorschlaege.hidden && !suche.contains(event.target)) vorschlaegeZu();
  });
  suche.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !vorschlaege.hidden) {
      event.preventDefault();
      event.stopPropagation();
      vorschlaegeZu(event.target === input ? null : filterKnopf);
    }
  });

  let timer;
  input.addEventListener("input", () => {
    if (input.value) vorschlaegeZu();
    else vorschlaegeAuf();
    clearTimeout(timer);
    timer = setTimeout(() => { state.query = input.value; apply(); }, 100);
  });
  input.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && input.value && vorschlaege.hidden) {
      event.preventDefault();
      input.value = "";
      state.query = "";
      apply();
    }
  });
  leeren.addEventListener("click", () => { input.value = ""; state.query = ""; apply(); input.focus(); });
  // Der Filterknopf erscheint nur mit Skript, das Vorschlagsfeld bleibt bis zum Öffnen verborgen.
  for (const b of herkunftKnoepfe) {
    b.addEventListener("click", () => {
      state.origin = state.origin === b.dataset.herkunft ? "" : b.dataset.herkunft;
      apply();
    });
  }
  $("[data-zuruecksetzen]").addEventListener("click", () => { zuruecksetzen(); input.focus(); });

  let suchStart = -Infinity;
  function zurSuche() {
    const wechsel = state.ansicht !== "katalog";
    if (wechsel) {
      history.pushState(null, "", "#katalog");
      zeigeAnsicht("katalog");
    }
    // Sofort fokussieren, damit schnell getippte Zeichen im Feld landen.
    input.focus({ preventScroll: true });
    const schwelle = suchSchwelle();
    // Nach einem Ansichtswechsel steht neuer Inhalt da: direkt hin. Innerhalb des Katalogs weich.
    if (wechsel ? window.scrollY !== schwelle : window.scrollY < schwelle) {
      suchStart = performance.now();
      window.scrollTo({ top: schwelle, behavior: wechsel ? "instant" : art() });
    }
  }

  // Taste / springt in die Suche
  document.addEventListener("keydown", (event) => {
    if (event.key !== "/" || event.metaKey || event.ctrlKey || event.altKey) return;
    if (event.target.closest("input, textarea, select, [contenteditable]")) return;
    event.preventDefault();
    zurSuche();
  });

  // ── Sprünge: Ansicht wechseln, Filter aufheben, weich scrollen ──
  // Ein Eintrag als Ziel wird kurz hervorgehoben (wie :target, das pushState nicht setzt).
  function hervorheben(ziel) {
    for (const el of $$(".ist-ziel")) el.classList.remove("ist-ziel");
    if (!ziel.matches(".entry")) return;
    void ziel.offsetWidth;
    ziel.classList.add("ist-ziel");
  }

  // Fokus an das Ziel, damit die Tastatur dort weitermacht. Ohne Scrollsprung.
  function fokussieren(ziel) {
    if (!ziel.matches("a, button, input, [tabindex]")) ziel.setAttribute("tabindex", "-1");
    ziel.focus({ preventScroll: true });
  }

  function springe(ziel, verhalten = art(), genau = false) {
    const gefiltert = ziel.closest(".entry[hidden], .collection[hidden]");
    if (gefiltert) zuruecksetzen(false);
    const ansicht = ansichtVon(ziel);
    if (ansicht && ansicht !== state.ansicht) zeigeAnsicht(ansicht);
    if (ziel.matches("[data-ansicht]")) {
      // Ansicht als Ziel: Die Tabs stehen oben, darunter beginnt die Ansicht.
      const oben = Math.max(0, $(".ansichten").getBoundingClientRect().top + window.scrollY - (parseFloat(getComputedStyle(site).getPropertyValue("--site-top")) || 0) - 12);
      if (genau || window.scrollY > oben) window.scrollTo({ top: oben, behavior: verhalten });
    } else {
      ziel.scrollIntoView({ behavior: verhalten, block: "start" });
    }
    hervorheben(ziel);
  }

  document.addEventListener("click", (event) => {
    const link = event.target.closest('a[href^="#"]');
    if (!link || !site.contains(link) || event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    blattZu(false);
    if (link.dataset.schnell === "suche") {
      event.preventDefault();
      zurSuche();
      return;
    }
    const id = decodeURIComponent(link.hash.slice(1));
    const ziel = id && document.getElementById(id);
    if (!ziel || !site.contains(ziel)) return;
    event.preventDefault();
    if (location.hash !== link.hash) history.pushState(null, "", link.hash);
    if (link.dataset.ansichtLink) {
      zeigeAnsicht(link.dataset.ansichtLink);
      springe(ziel);
      return;
    }
    fokussieren(ziel);
    springe(ziel);
  });

  function routen(beimLaden) {
    const id = decodeURIComponent(location.hash.slice(1));
    const ziel = id ? document.getElementById(id) : null;
    const gefiltert = ziel?.closest(".entry[hidden], .collection[hidden]");
    if (gefiltert) zuruecksetzen(false);
    zeigeAnsicht(ansichtVon(ziel) || (ziel && site.contains(ziel) ? state.ansicht : "katalog"));
    if (!ziel || !site.contains(ziel)) return;
    // Beim Laden direkt zum Ziel. Bei Zurück und Vor stellt der Browser die Stelle selbst wieder her.
    if (beimLaden) {
      // Der Browser springt beim Laden selbst zum Anker, teils erst nach dem Skript. Danach korrigieren.
      const los = () => springe(ziel, "instant", true);
      requestAnimationFrame(los);
      if (document.readyState !== "complete") window.addEventListener("load", () => requestAnimationFrame(los), { once: true });
    }
    else if (gefiltert) requestAnimationFrame(() => springe(ziel));
  }
  window.addEventListener("hashchange", () => routen(false));
  window.addEventListener("popstate", () => routen(false));

  // ── Inhaltsblatt über der Leiste ─────────────────────
  function blattAuf() {
    blatt.hidden = false;
    blattKnopf.setAttribute("aria-expanded", "true");
    (blatt.querySelector("a[aria-current]") || blatt.querySelector("a"))?.focus();
  }
  function blattZu(zurueck) {
    if (blatt.hidden) return;
    blatt.hidden = true;
    blattKnopf.setAttribute("aria-expanded", "false");
    if (zurueck) blattKnopf.focus();
  }
  blattKnopf.hidden = false;
  blattKnopf.addEventListener("click", () => (blatt.hidden ? blattAuf() : blattZu(true)));
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !blatt.hidden) { event.preventDefault(); blattZu(true); }
  });
  document.addEventListener("pointerdown", (event) => {
    if (!blatt.hidden && !blatt.contains(event.target) && !blattKnopf.contains(event.target)) blattZu(false);
  });

  // ── Aktuelle Stelle in Seitenindex, Blatt und Leiste ──
  const indexLinks = $$(".seitenindex a, .index-blatt a");
  const ziele = Array.from(new Set(indexLinks.map((a) => a.hash.slice(1)))).filter((id) => document.getElementById(id));
  const sichtbar = new Set();
  function markieren() {
    const aktuell = ziele.filter((id) => sichtbar.has(id) && ansichtVon(document.getElementById(id)) === state.ansicht).pop() || state.ansicht;
    for (const a of indexLinks) {
      if (a.hash.slice(1) === aktuell) a.setAttribute("aria-current", "location");
      else a.removeAttribute("aria-current");
    }
    for (const a of stationLinks) {
      if (state.ansicht === "einstiege" && a.hash.slice(1) === aktuell) a.setAttribute("aria-current", "location");
      else a.removeAttribute("aria-current");
    }
  }
  let beobachter = null;
  function beobachten() {
    if (!("IntersectionObserver" in window)) return;
    if (!beobachter) {
      beobachter = new IntersectionObserver((liste) => {
        for (const e of liste) {
          if (e.isIntersecting) sichtbar.add(e.target.id);
          else sichtbar.delete(e.target.id);
        }
        markieren();
      }, { rootMargin: "0px 0px -65% 0px" });
      for (const id of ziele) beobachter.observe(document.getElementById(id));
    }
    markieren();
  }

  suche.hidden = false;
  herkunftBox.hidden = false;
  apply(false);
  routen(true);
})();
