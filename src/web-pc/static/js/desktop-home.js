"use strict";
/* Accueil ordinateur : cartes et sources existantes, une rangée par thème. */
const DesktopHome = (() => {
  let page = null;

  class HomePage {
    constructor(main, route) {
      this.route = route;
      this.alive = true;
      this.owner = App.user.id;
      this.rails = [];
      this.selectionKeys = new Set();
      this.selectionPending = Promise.resolve();
      this.resume = new HomeResume(route);
      HomeSections.attach(this.resume.root, "resume", App.t("home.resume"));
      this.invitation = new HomeVotes(this);
      this.root = App.el("div.desktop-home", {}, Views.acousticInvitation(), this.resume.root);
      App.clear(main).append(this.root);
    }

    current() { return this.alive && !this.route.stale && this.root.isConnected && App.user && App.user.id === this.owner; }

    rail(title, options) {
      const rail = new AlbumRail(title, options);
      HomeSections.attach(rail.root, options.sectionKey || options.className, title, () => { rail.update(); rail.fillIfShort(); });
      this.rails.push(rail);
      this.root.append(rail.root);
      return rail;
    }

    albumNodes(albums) {
      const nodes = albums.length ? Array.from(Views.albumGrid(albums).children) : [];
      nodes.forEach((node, index) => { node.dataset.albumId = albums[index].id; });
      return nodes;
    }

    /** Bouton « lecture aléatoire » d'une rangée d'albums : titres piochés dans toute sa sélection, sans toucher à son affichage. */
    addRandom(rail, title) {
      if (!App.can("stream")) return;
      const label = App.t("home.random_play", {title});
      rail.action("home-random", "shuffle", label, () => this.playRandom(rail));
    }

    async playRandom(rail) {
      const source = rail.albumSource;
      if (!source) return;
      const isLatest = App.player.requestPlayback();
      const current = () => this.current() && isLatest() && rail.albumSource === source;
      try {
        const ids = await source.all(current);
        if (!current()) return;
        if (!ids.length) { App.toast(App.t("home.random_empty"), "error"); return; }
        const {songs} = await App.api.post("/api/home/mix", {albumIds: ids});
        if (!current()) return;
        if (!songs.length) { App.toast(App.t("mix.empty"), "error"); return; }
        App.player.playList(songs, 0);
        App.toast(App.plural("album.tracks", songs.length));
      } catch (error) { if (current()) App.toast(App.errorText(error), "error"); }
    }

    async load(rail, request, show) {
      rail.empty(App.t("home.loading"));
      try {
        const data = await request();
        if (this.current()) show(data);
      } catch (error) {
        if (this.current()) { rail.root.hidden = false; rail.error(error, () => this.load(rail, request, show)); }
      }
    }

    start() {
      this.invitation.load(); // sans attendre : la rangée du vote arrive sous la reprise, le reste ne l'attend pas
      this.recommendations();
      this.personal();
      this.releases();
      this.newest();
      this.compilations();
      return this.root;
    }

    recommendations() {
      const rail = this.rail(App.t("home.recommendations"), {href: "#/listen-later", className: ".home-received"});
      rail.root.hidden = true;
      const show = data => {
        rail.root.hidden = !data.recommendations.length;
        rail.track.replaceChildren(...data.recommendations.map(group => ListenLaterUI.preview(group)));
        rail.status.textContent = "";
        rail.update();
      };
      this.load(rail, () => ListenLaterUI.load(), show);
      this.offRecommendations = App.live.on("recommendations", () => {
        if (this.current()) this.load(rail, () => ListenLaterUI.load(true), show);
      });
    }

    personal() {
      const recent = this.rail(App.t("home.personal_recent"), {className: ".home-recent"});
      recent.albumSource = HomeAlbumSource.recent();
      const seen = new Set();
      const show = data => {
        recent.albumSource.append({albums: data.recent, next: data.nextBefore});
        const albums = data.recent.filter(album => !seen.has(album.id) && seen.add(album.id));
        recent.append(this.albumNodes(albums));
        if (!seen.size) recent.empty(App.t("home.no_recent"));
        recent.more(data.nextBefore === null ? null : async () => {
          const next = await App.api.get("/api/home/personal", {before: data.nextBefore});
          if (this.current()) show(next);
        });
      };
      this.addRandom(recent, App.t("home.personal_recent"));
      this.load(recent, () => App.api.get("/api/home/personal"), show);
      this.personalSelections(recent);
    }

    /* Plus longues à calculer, les sélections arrivent à part et se placent sous « Écoutés récemment ». */
    async personalSelections(recent) {
      try {
        const data = await App.api.get("/api/home/selections");
        if (!this.current()) return;
        this.selectionKeys = new Set(data.selectionExclusions || []);
        this.selections(data.selections || [], recent.root);
      } catch (error) {
        if (this.current()) recent.error(error, () => this.personalSelections(recent));
      }
    }

    selections(rows, after) {
      for (const row of rows) {
        if (!row.albums.length) continue;
        const title = row.kind === "style"
          ? App.t("home.style_selection", {style: App.t("home.family_" + row.family)})
          : App.t("home.selection_" + row.kind, {album: row.seed.album || row.seed.title, artist: row.seed.artist});
        const rail = this.rail(title, {className: ".home-suggestions.home-suggestions-" + row.kind,
          sectionKey: "selection." + row.kind + "." + (row.family || row.seed.albumId || row.seed.id)});
        const artists = new Set();
        this.selectionAlbums(rail, row, artists);
        if (row.kind === "style") {
          const refresh = App.setIcon(App.el("button.icon-button.home-selection-refresh", {type: "button",
            title: App.t("home.other_selection"), "aria-label": App.t("home.other_selection"), onclick: async () => {
              if (rail.loading) return;
              rail.loading = true;
              rail.update();
              refresh.disabled = true;
              try { await this.selectionRequest(rail, {family: row.family, refresh: App.requestId()}, artists, true); }
              catch (error) { if (this.current()) rail.error(error, () => refresh.click()); }
              finally { refresh.disabled = false; rail.loading = false; rail.update(); }
            }}), "refresh", 18);
          rail.root.querySelector(".home-rail-controls").prepend(refresh);
        }
        this.addRandom(rail, title);
        after.after(rail.root);
        after = rail.root;
      }
    }

    selectionAlbums(rail, page, artists) {
      if (!rail.albumSource) rail.albumSource = HomeAlbumSource.selection(() => ({
        excluded: new Set(this.selectionKeys), artists: new Set(artists)}));
      rail.albumSource.append(page);
      (page.albumKeys || []).forEach(key => this.selectionKeys.add(key));
      (page.artistKeys || []).forEach(key => artists.add(key));
      rail.append(this.albumNodes(page.albums));
      rail.more(page.next ? () => this.selectionRequest(rail, {after: page.next}, artists) : null);
    }

    selectionRequest(rail, request, artists, replace = false) {
      const load = this.selectionPending.then(async () => {
        if (!this.current() || !rail.alive) return;
        const page = await App.api.post("/api/home/selection", {...request,
          excluded: [...this.selectionKeys], artists: replace ? [] : [...artists]});
        if (!this.current() || !rail.alive) return;
        if (replace && !page.albums.length) {
          rail.empty(App.t(page.next ? "home.selection_search_more" : "home.no_other_selection"));
          rail.more(page.next ? () => this.selectionRequest(rail, {after: page.next}, artists, true) : null);
          return;
        }
        if (replace) { rail.albumSource = null; rail.track.replaceChildren(); rail.track.scrollLeft = 0; artists.clear(); }
        this.selectionAlbums(rail, page, artists);
      });
      this.selectionPending = load.catch(() => {});
      return load;
    }

    releases() {
      const rail = this.rail(App.t("weekly.title"), {href: "#/news/releases", className: ".home-releases"});
      const monday = WeeklyReleaseView.mondayFor(new Date());
      const seen = new Set();
      const show = data => {
        const cards = data.cards.filter(card => !seen.has(card.id) && seen.add(card.id));
        rail.append(cards.map(card => WeeklyRadar.card(card)));
        if (!seen.size) rail.empty(App.t(data.empty === "no-sources" ? "weekly.no_sources" : "weekly.radar_empty"));
        rail.more(data.next == null ? null : async () => {
          const next = await WeeklyRadar.read(monday, "all", data.next);
          if (this.current()) show(next);
        });
      };
      this.load(rail, () => WeeklyRadar.read(monday), show);
    }

    newest() {
      const rail = this.rail(App.t("home.newest"), {href: "#/albums/newest", className: ".home-newest"});
      rail.albumSource = HomeAlbumSource.newest();
      this.addRandom(rail, App.t("home.newest"));
      this.load(rail, () => App.api.get("/api/home"), data => {
        rail.albumSource.append({albums: data.newest, next: 0});
        rail.append(this.albumNodes(data.newest));
        if (!data.newest.length) rail.empty(App.t("home.empty"));
      });
    }

    compilations() {
      const title = App.t("home.compilations");
      const rail = this.rail(title, {className: ".home-compilations"});
      rail.root.hidden = true;
      const show = data => {
        rail.albumSource = HomeAlbumSource.compilations();
        rail.albumSource.append({albums: data.albums, next: data.available ? data.folderId : null});
        rail.root.hidden = !data.available;
        rail.root.querySelector("h2").replaceChildren(App.el("a.home-rail-title", {href: "#/artist/" + data.folderId,
          text: title, "aria-label": App.t("home.see_section", {title})}));
        rail.track.replaceChildren();
        rail.track.scrollLeft = 0;
        rail.append(this.albumNodes(data.albums));
        if (!data.albums.length) rail.empty(App.t("home.empty"));
      };
      const draw = () => this.load(rail, () => App.api.get("/api/home/compilations"), show);
      const label = App.t("home.other_compilations");
      const refresh = App.setIcon(App.el("button.icon-button.home-compilations-refresh", {type: "button", title: label,
        "aria-label": label, onclick: async () => {
          refresh.disabled = true;
          try { await draw(); } finally { refresh.disabled = false; }
        }}), "refresh", 18);
      rail.root.querySelector(".home-rail-controls").prepend(refresh);
      this.addRandom(rail, title);
      draw();
    }

    destroy() {
      this.alive = false;
      this.resume.destroy();
      this.invitation.destroy();
      this.rails.forEach(rail => rail.destroy());
      if (this.offRecommendations) this.offRecommendations();
    }
  }

  function destroy() { if (page) page.destroy(); page = null; }
  function render(main, route) { destroy(); page = new HomePage(main, route); return page.start(); }
  return {render, destroy};
})();
