/* ==========================================================================
   BIZ Geo – Frage-Bot
   Beantwortet Fragen ausschliesslich aus den Inhalten dieser Website.
   Läuft vollständig im Browser: lädt assets/search-index.json (Texte und Index
   in der Sprache der Region) und sucht den passendsten Abschnitt per
   Stichwort-Überschneidung. Keine Eingabe verlässt die Website.
   ========================================================================== */
(function () {
  "use strict";

  /* Texte, Kurzantworten (FAQ) und Suchindex kommen je Sprachregion aus
     assets/search-index.json (erzeugt von _build/chatbot.py aus den übersetzten Seiten). */
  var UI = null, FAQ = [], STOP = new Set(), INDEX = [];

  function norm(s) {
    return (s || "").toLowerCase()
      .normalize("NFD").replace(/[\u0300-\u036f]/g, "")       // Akzente weg: é→e, ü→u, à→a …
      .replace(/ß/g, "ss").replace(/[’']/g, " ")
      .replace(/[^a-z0-9\s-]/g, " ").replace(/\s+/g, " ").trim();
  }
  function tokens(s) {
    return norm(s).split(" ").filter(function (w) { return w.length > 2 && !STOP.has(w); });
  }

  // Ein Stichwort passt, wenn ein Frage-Wort das Stichwort enthält, umgekehrt,
  // oder beide dieselben ersten fünf Zeichen teilen (fängt Beugungen wie
  // „kostet"/„kosten" oder „inscrire"/„inscription").
  function faqHit(keyword, qToks) {
    var kw = norm(keyword);
    return qToks.some(function (t) {
      return t === kw || t.indexOf(kw) === 0 || kw.indexOf(t) === 0 ||
             (kw.length >= 5 && t.length >= 5 && kw.slice(0, 5) === t.slice(0, 5));
    });
  }

  function load() {
    return fetch("assets/search-index.json")
      .then(function (r) { return r.json(); })
      .then(function (data) {
        UI = data.ui; FAQ = data.faq || [];
        STOP = new Set(norm(data.stop || "").split(" "));
        INDEX = (data.index || []).map(function (e) {
          return { page: e.page, url: e.url, title: e.title, text: e.text,
                   toks: tokens(e.title + " " + e.title + " " + e.text) };
        });
      });
  }

  function search(query) {
    var q = tokens(query);
    if (!q.length) return [];
    var scored = INDEX.map(function (e) {
      var score = 0;
      q.forEach(function (w) {
        e.toks.forEach(function (t) {
          if (t === w) score += 2;
          else if (t.indexOf(w) === 0 || w.indexOf(t) === 0) score += 1;
        });
      });
      return { e: e, score: score };
    }).filter(function (s) { return s.score > 0; });
    scored.sort(function (a, b) { return b.score - a.score; });
    return scored;
  }

  function snippet(text, query) {
    var q = tokens(query);
    var sentences = text.split(/(?<=[.!?])\s+/);
    var best = sentences[0] || text, bestScore = -1;
    sentences.forEach(function (s) {
      var t = norm(s), sc = 0;
      q.forEach(function (w) { if (t.indexOf(w) >= 0) sc++; });
      if (sc > bestScore) { bestScore = sc; best = s; }
    });
    if (best.length > 240) best = best.slice(0, 237) + "…";
    return best;
  }

  function answer(query) {
    var qToks = tokens(query);
    // 1) Kuratierte Kurzantworten zuerst
    for (var i = 0; i < FAQ.length; i++) {
      if (FAQ[i].k.some(function (kw) { return faqHit(kw, qToks); })) {
        var f = FAQ[i], hit = INDEX.filter(function (e) { return e.url === f.url; })[0];
        return { text: f.a, link: f.url, linkLabel: hit ? hit.title : UI.mehr };
      }
    }
    // 2) Freitextsuche im Index
    var res = search(query);
    if (!res.length) {
      return { text: UI.nichts, link: "kontakt.html", linkLabel: UI.kontakt };
    }
    var top = res[0].e;
    // Seitenname voranstellen, wenn der Abschnitt nicht selbst so heisst (z. B. «Module B4 … · Cours inclus»)
    function label(e) { return e.page && e.page !== e.title ? e.page + " · " + e.title : e.title; }
    return { text: snippet(top.text, query), link: top.url, linkLabel: label(top),
             more: res.slice(1, 3).map(function (r) { return { url: r.e.url, title: label(r.e) }; }) };
  }

  /* ----------------------------------------------------------------- UI ---- */
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function build() {
    var root = el("div", "bot");
    root.innerHTML =
      '<button class="bot__fab" aria-expanded="false">' +
        '<svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true">' +
        '<path fill="currentColor" d="M12 3C6.98 3 3 6.58 3 11c0 2.05.86 3.92 2.28 5.35L4 21l4.9-1.3c.98.3 2.03.46 3.1.46 5.02 0 9-3.58 9-8s-3.98-8.16-9-8.16z"/>' +
        '<circle cx="8.5" cy="11" r="1.2" fill="#16202B"/><circle cx="12" cy="11" r="1.2" fill="#16202B"/><circle cx="15.5" cy="11" r="1.2" fill="#16202B"/></svg>' +
      '</button>' +
      '<section class="bot__panel" role="dialog" aria-hidden="true">' +
        '<header class="bot__head">' +
          '<span><strong></strong><small></small></span>' +
          '<button class="bot__close">&times;</button>' +
        '</header>' +
        '<div class="bot__log" aria-live="polite"></div>' +
        '<div class="bot__chips"></div>' +
        '<form class="bot__form">' +
          '<input class="bot__input" type="text" autocomplete="off">' +
          '<button class="bot__send">→</button>' +
        '</form>' +
      '</section>';
    document.body.appendChild(root);

    var fab = root.querySelector(".bot__fab");
    var panel = root.querySelector(".bot__panel");
    var log = root.querySelector(".bot__log");
    var chips = root.querySelector(".bot__chips");
    var form = root.querySelector(".bot__form");
    var input = root.querySelector(".bot__input");
    var opened = false;

    // Texte der Region einsetzen (als Text, nicht als HTML)
    fab.setAttribute("aria-label", UI.fab);
    panel.setAttribute("aria-label", UI.dialog);
    root.querySelector(".bot__head strong").textContent = UI.titel;
    root.querySelector(".bot__head small").textContent = UI.untertitel;
    root.querySelector(".bot__close").setAttribute("aria-label", UI.schliessen);
    input.placeholder = UI.platzhalter;
    input.setAttribute("aria-label", UI.eingabe);
    root.querySelector(".bot__send").setAttribute("aria-label", UI.senden);

    function add(role, node) {
      var row = el("div", "bot__msg bot__msg--" + role);
      if (typeof node === "string") row.textContent = node; else row.appendChild(node);
      log.appendChild(row);
      log.scrollTop = log.scrollHeight;
      return row;
    }

    function respond(text) {
      var r = answer(text);
      var wrap = el("div");
      wrap.appendChild(el("p", "bot__ans", r.text));
      if (r.link) {
        var a = el("a", "bot__link", r.linkLabel + " →");
        a.href = r.link;
        wrap.appendChild(a);
      }
      if (r.more && r.more.length) {
        var more = el("div", "bot__more", UI.auch);
        r.more.forEach(function (m, i) {
          var a = el("a", null, m.title); a.href = m.url;
          more.appendChild(a);
          if (i < r.more.length - 1) more.appendChild(document.createTextNode(" · "));
        });
        wrap.appendChild(more);
      }
      add("bot", wrap);
    }

    function ask(text) {
      add("user", text);
      chips.innerHTML = "";
      setTimeout(function () { respond(text); }, 250);
    }

    (UI.vorschlaege || []).forEach(function (s) {
      var c = el("button", "bot__chip", s);
      c.type = "button";
      c.addEventListener("click", function () { ask(s); });
      chips.appendChild(c);
    });

    function open() {
      opened = true;
      panel.classList.add("is-open");
      panel.setAttribute("aria-hidden", "false");
      fab.setAttribute("aria-expanded", "true");
      if (!log.dataset.greeted) {
        add("bot", UI.gruss);
        log.dataset.greeted = "1";
      }
      setTimeout(function () { input.focus(); }, 60);
    }
    function close() {
      opened = false;
      panel.classList.remove("is-open");
      panel.setAttribute("aria-hidden", "true");
      fab.setAttribute("aria-expanded", "false");
      fab.focus();
    }

    fab.addEventListener("click", function () { opened ? close() : open(); });
    root.querySelector(".bot__close").addEventListener("click", close);
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && opened) close(); });
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var v = input.value.trim();
      if (!v) return;
      input.value = "";
      ask(v);
    });
  }

  // Der Bot erscheint erst, wenn Texte und Index der Region geladen sind
  document.addEventListener("DOMContentLoaded", function () {
    load().then(build).catch(function () { /* ohne Index kein Bot */ });
  });
})();
