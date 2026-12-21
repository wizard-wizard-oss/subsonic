"use strict";
/* Paroles du titre en cours, à droite à la place du salon ou agrandies au-dessus du lecteur.
   Paroles synchronisées : la ligne chantée reste au milieu. Les mots s’allument selon leurs horodatages.
   Paroles simples : défilement estimé d'après l'avancement du titre, mis en pause
   quelques secondes dès qu'on fait défiler soi-même. Au-dessus, un cadre d'anecdotes (sortie de l'album, la chanson,
   l'artiste) qui change toutes les 14 s, comme sur le Pi. */

const FACT_SECONDS = 14;

/** « [01:02.50]texte » -> [{start_ms: 62500, text}] (lignes sans horodatage ignorées). */
function parseLrc(text) {
  const lines = [];
  for (const line of (text || "").split(/\r?\n/)) {
    const match = line.match(/^\[(\d+):(\d+(?:\.\d+)?)\](.*)$/);
    if (match) lines.push({start_ms: Number(match[1]) * 60000 + Math.round(Number(match[2]) * 1000),
                          text: match[3].trim()});
  }
  return lines.sort((a, b) => a.start_ms - b.start_ms);
}

/** Durée relative de chant : groupes de voyelles et pause de ponctuation. */
function lyricWeight(text) {
  const vowels = text.normalize("NFD").replace(/\p{M}/gu, "").match(/[aeiouyœæ]+/gi);
  return (vowels?.length || 1) + (/[.,;:!?…] *$/u.test(text.trimEnd()) ? 0.5 : 0);
}

/** Calcul unique au chargement. Les longs intervalles laissent une pause avant la ligne suivante. */
function estimateLyrics(lines, duration) {
  const measures = lines.map((line, i) => {
    const tokens = line.text.match(/\S+\s*/gu) || [];
    const weights = tokens.map(lyricWeight);
    const total = weights.reduce((sum, weight) => sum + weight, 0);
    const gap = (lines[i + 1]?.start_ms ?? duration * 1000) - line.start_ms;
    return {tokens, weights, total, gap};
  });
  const rates = measures.filter(m => m.total && m.gap > 0).map(m => m.gap / m.total).sort((a, b) => a - b);
  const typical = rates[Math.floor((rates.length - 1) / 2)];
  return lines.map((line, i) => {
    const {tokens, weights, total, gap} = measures[i];
    if (!total || !(gap > 0)) return line;
    const span = Math.min(gap, 2 * typical * total);
    let elapsed = 0;
    const words = tokens.map((text, index) => {
      const start_ms = line.start_ms + Math.round(span * elapsed / total);
      elapsed += weights[index];
      return {text, start_ms};
    });
    return {...line, words, end_ms: line.start_ms + Math.round(span)};
  });
}

class LyricsPanel {
  constructor(player) {
    const el = App.el;
    this.player = player;
    this.root = document.getElementById("lyrics-panel");
    this.body = el("div.lyrics-body");
    this.title = el("div.lyrics-song");
    this.factBox = this.createFacts();
    this.escapeHint = el("small.lyrics-escape", {text: App.t("lyrics.reduce_hint"), hidden: true});
    App.append(this.root, [this.createHeader(), this.title, this.createOption(), this.factBox, this.body, this.escapeHint]);
    this.facts = [];
    this.factIndex = 0;
    this.factTimer = null;
    this.songId = null;
    this.resetLines();
    this.userScrolledAt = 0;
    this.bindEvents();
  }

  createOption() {
    const key = "betterLyrics";
    this.better = App.el("input.lyrics-better", {type: "checkbox", checked: App.local.get(key, false) === true,
      onchange: () => {
        App.local.set(key, this.better.checked);
        if (this.player.current) this.load(this.player.current, false);
      }});
    return App.el("label.lyrics-option", {}, this.better, App.t("lyrics.enriched"));
  }

  createHeader() {
    const el = App.el;
    this.expandButton = el("button.lyrics-expand", {type: "button", "aria-expanded": "false",
      "aria-controls": this.root.id, onclick: () => this.setExpanded(!this.isExpanded())},
      App.icon("chevronLeft", 16), el("span", {text: App.t("lyrics.expand")}));
    return el("header.lyrics-head", {}, el("h2", {}, App.icon("mic", 17), App.t("lyrics.title")),
      el("div.lyrics-actions", {}, this.expandButton,
        el("button.icon-button", {type: "button", title: App.t("lyrics.close"),
          "aria-label": App.t("lyrics.close"), onclick: () => this.close()}, App.icon("close", 18))));
  }

  createFacts() {
    const el = App.el;
    this.factPhoto = el("img.fact-photo", {alt: "", hidden: true, referrerPolicy: "no-referrer"});
    this.factKind = el("strong.fact-kind");
    this.factText = el("p.fact-text");
    return el("button.facts-box", {type: "button", hidden: true, title: App.t("lyrics.next_fact"),
      "aria-label": App.t("lyrics.facts"), onclick: () => this.showFact()},
      this.factPhoto, el("span.fact-words", {}, this.factKind, this.factText));
  }

  bindEvents() {
    for (const kind of ["wheel", "pointerdown", "keydown"]) {
      this.body.addEventListener(kind, () => { this.userScrolledAt = Date.now(); });
    }
    App.bus.on("player", () => this.follow());
    App.bus.on("layout", () => this.centerCurrent());
    window.addEventListener("resize", () => this.centerCurrent());
    this.root.addEventListener("transitionend", event => {
      if (event.target === this.root && ["width", "top"].includes(event.propertyName)) this.centerCurrent();
    });
  }

  isOpen() { return document.body.dataset.lyrics === "open"; }

  isExpanded() { return document.body.dataset.lyricsExpanded === "true"; }

  setExpanded(expanded) {
    expanded = expanded && this.isOpen();
    if (expanded) document.body.dataset.lyricsExpanded = "true";
    else delete document.body.dataset.lyricsExpanded;
    this.expandButton.setAttribute("aria-expanded", String(expanded));
    App.setIcon(this.expandButton, expanded ? "chevronRight" : "chevronLeft", 16, false,
      App.t(expanded ? "lyrics.reduce" : "lyrics.expand"));
    this.escapeHint.hidden = !expanded;
    requestAnimationFrame(() => this.centerCurrent());
  }

  /** true si le karaoké était agrandi : Échap conserve les paroles ouvertes à droite. */
  collapse() {
    if (!this.isExpanded()) return false;
    this.setExpanded(false);
    this.expandButton.focus();
    return true;
  }

  /** La mise en page change sans nouvelle ligne chantée : recentrer aussi à la fin de la transition. */
  centerCurrent() {
    if (!this.isOpen()) return;
    const node = this.lines[this.current]?.node;
    if (node) this.scrollTo(node, 2);
    else if (this.plainNodes.length) { this.plainScrolledAt = 0; this.sync(); }
  }

  toggle() { if (this.isOpen()) this.close(); else this.open(); }

  open() {
    document.body.dataset.lyrics = "open";
    this.follow();
  }

  /** Fermé : plus d'anecdotes qui tournent ; à la réouverture, paroles et anecdotes sont rechargées (gardées par le serveur). */
  close() {
    const focused = this.root.contains(document.activeElement);
    this.setExpanded(false);
    delete document.body.dataset.lyrics;
    this.songId = null;
    this.resetLines();
    this.clearFacts();
    if (focused) document.querySelector(".lyrics-toggle")?.focus();
  }

  /** Appelé à chaque changement du lecteur : nouveau titre -> nouvelles paroles ; sinon, suivre le rythme. */
  follow() {
    if (!this.isOpen()) return;
    const song = this.player.current;
    if (!song) {
      this.resetLines();
      this.message(App.t("lyrics.nothing_playing"));
      this.songId = null;
      this.clearFacts();
      return;
    }
    if (song.id !== this.songId) { this.load(song); return; }
    this.sync();
  }

  message(text) {
    App.clear(this.body).appendChild(App.el("p.lyrics-message", {text}));
  }

  resetLines() {
    if (this.wordFrame) cancelAnimationFrame(this.wordFrame);
    this.wordFrame = 0;
    this.wordTimed = false;
    this.lines = [];
    this.activeLines = new Set();
    this.plainNodes = [];
    this.plainScrolledAt = 0;
    this.current = -1;
  }

  async load(song, withFacts = true) {
    const request = this.request = {};
    this.songId = song.id;
    this.resetLines();
    this.title.textContent = song.title + (song.artist ? " — " + song.artist : "");
    this.message(App.t("lyrics.searching"));
    if (withFacts) this.loadFacts(song);
    let found = {};
    try {
      found = await App.api.get("/api/lyrics", {artist: song.artist || "", title: song.title || "",
                                                album: song.album || "", duration: song.duration || 0,
                                                ...(this.better.checked ? {better: "1"} : {})});
    } catch (error) { /* rien trouvé : message ci-dessous */ }
    if (this.request !== request || this.songId !== song.id) return;               // le titre a changé pendant la recherche
    App.clear(this.body);
    this.wordTimed = !!found.timedLines?.length;
    let lines = this.wordTimed ? found.timedLines : parseLrc(found.synced);
    let estimated = false;
    if (this.better.checked && !this.wordTimed && lines.length) {
      lines = estimateLyrics(lines, song.duration);
      estimated = lines.some(line => line.words?.length);
      this.wordTimed = estimated;
    }
    if (lines.length) {
      this.lines = lines.map(line => this.renderLine(line));
    } else if (found.plain) {
      this.plainNodes = found.plain.split("\n").map(line => this.body.appendChild(App.el("p.lyric-plain", {text: line || " "})));
    } else {
      this.message(App.t("lyrics.none"));
      return;
    }
    const timing = estimated ? App.t("lyrics.estimated") : this.lines.length ? "" : App.t("lyrics.not_synced");
    this.body.appendChild(App.el("small.lyrics-source", {
      text: App.t("lyrics.source", {source: found.src}) + timing}));
    this.sync();
  }

  renderLine(line) {
    const words = (line.words || []).map(word => ({...word, node: App.el("span.lyric-word", {text: word.text})}));
    const node = App.el("p.lyric-line");
    if (words.length) App.append(node, words.map(word => word.node));
    else node.textContent = line.text || "♪";
    this.body.appendChild(node);
    return {...line, node, words};
  }

  sync() {
    const audio = this.player.audio;
    if (this.lines.length) {
      this.syncLines(audio.currentTime * 1000);
      this.scheduleWordSync();
    } else if (this.plainNodes.length && isFinite(audio.duration) && audio.duration > 0) {
      if (Date.now() - (this.plainScrolledAt || 0) < 1500) return;     // pas besoin de bouger plus souvent
      this.plainScrolledAt = Date.now();
      const progress = Math.min(1, Math.max(0, (audio.currentTime - 8) / Math.max(1, audio.duration - 30)));
      this.scrollTo(this.plainNodes[Math.min(this.plainNodes.length - 1, Math.floor(progress * this.plainNodes.length))], 3);
    }
  }

  /** Les débuts et fins explicites permettent aux voix de se chevaucher et laissent les silences sans surbrillance. */
  syncLines(now) {
    const active = new Set();
    let current = -1;
    for (const [i, line] of this.lines.entries()) {
      if (line.start_ms > now) break;
      const end = line.end_ms ?? this.lines[i + 1]?.start_ms ?? Infinity;
      if (now >= end) continue;
      active.add(i);
      current = i;
      if (!this.activeLines.has(i)) line.node.classList.add("current");
      for (const word of line.words) word.node.classList.toggle("sung", word.start_ms <= now);
    }
    for (const i of this.activeLines) {
      if (!active.has(i)) {
        this.lines[i].node.classList.remove("current");
        for (const word of this.lines[i].words) word.node.classList.remove("sung");
      }
    }
    this.activeLines = active;
    if (this.current === current) return;
    this.current = current;
    if (current >= 0) this.scrollTo(this.lines[current].node, 2);
  }

  /** Les événements du lecteur peuvent être espacés de plusieurs mots. Lire son horloge pendant la lecture. */
  scheduleWordSync() {
    if (!this.wordTimed || !this.player.playing || this.wordFrame) return;
    this.wordFrame = requestAnimationFrame(() => {
      this.wordFrame = 0;
      if (this.isOpen() && this.player.playing) this.sync();
    });
  }

  /* ---------- anecdotes ---------- */
  async loadFacts(song) {
    this.clearFacts();
    if (!song.artist || !song.title) return;
    let found = {};
    try {
      found = await App.api.get("/api/facts", {artist: song.artist, title: song.title, album: song.album || "",
                                               artistId: song.artistId || ""});
    } catch (error) { return; }
    if (this.songId !== song.id || !this.isOpen()) return;      // le titre a changé ou le panneau est fermé
    this.facts = found.facts || [];
    if (!this.facts.length) return;
    this.factPhoto.hidden = !found.img;
    if (found.img) this.factPhoto.src = found.img;
    this.factBox.hidden = false;
    this.showFact();
  }

  /** Anecdote suivante (au clic, ou toutes les 14 s). */
  showFact() {
    if (!this.facts.length) return;
    const fact = this.facts[this.factIndex % this.facts.length];
    this.factIndex++;
    this.factKind.textContent = fact.k;
    this.factText.textContent = fact.t;
    clearTimeout(this.factTimer);
    this.factTimer = this.facts.length > 1 ? setTimeout(() => this.showFact(), FACT_SECONDS * 1000) : null;
  }

  clearFacts() {
    clearTimeout(this.factTimer);
    this.factTimer = null;
    this.facts = [];
    this.factIndex = 0;
    this.factBox.hidden = true;
    this.factPhoto.hidden = true;
  }

  /** Amène une ligne au milieu (ou au tiers), sauf si la personne fait défiler elle-même depuis peu. */
  scrollTo(node, fraction) {
    if (Date.now() - this.userScrolledAt < 8000 || !this.body.scrollTo) return;
    const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    this.body.scrollTo({top: node.offsetTop - this.body.clientHeight / fraction + node.clientHeight / 2,
      behavior: reduced ? "instant" : "smooth"});
  }
}
