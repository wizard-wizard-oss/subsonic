"use strict";
/* Albums en lice d'une campagne (écran d'administration) : liste avec retrait, recherche dans la bibliothèque et
   ajout. Le serveur écarte les doublons ; la liste, indexée par identifiant, n'affiche jamais deux fois un album. */
class VotesAdminAlbums {
  /** onMessage(texte, erreur) : zone de message de l'écran, à côté des boutons ; isCurrent() : page toujours affichée ? */
  constructor(campaignId, albums, isCurrent, onMessage) {
    this.campaignId = campaignId;
    this.isCurrent = isCurrent;
    this.onMessage = onMessage;
    this.rows = new Map();
    this.list = App.el("ul.votes-admin-album-list");
    this.results = App.el("ul.votes-admin-results");
    this.input = App.el("input.votes-admin-search-input", {type: "search", maxLength: 100,
      "aria-label": VotesAdminAlbums.t("search")});
    this.root = App.el("section.votes-admin-albums", {}, App.el("h2", {text: VotesAdminAlbums.t("albums")}), this.list,
      App.el("form.votes-admin-search", {onsubmit: event => { event.preventDefault(); this.search(); }}, this.input,
        App.el("button.votes-admin-search-button", {type: "submit", text: VotesAdminAlbums.t("search_button")})),
      this.results);
    albums.forEach(album => this.show(album));
  }

  static t(key, params) { return App.t("votes.admin." + key, params); }

  show(album) {
    if (this.rows.has(album.id)) return;
    const row = App.el("li.votes-admin-album", {dataset: {albumId: album.id}},
      VotesUI.cover(this.campaignId, album, 40),
      App.el("span.votes-admin-album-name", {}, App.el("strong", {text: album.title}), App.el("span.muted", {text: album.artist})),
      App.el("button", {type: "button", text: VotesAdminAlbums.t("remove"), onclick: () => this.remove(album.id)}));
    this.rows.set(album.id, row);
    this.list.appendChild(row);
  }

  /** Retrait ; si le serveur n'a rien retiré (album déjà retiré ailleurs), la liste affichée est relue. */
  async remove(albumId) {
    try {
      const done = await App.api.post("/api/votes/admin/album/remove", {id: this.campaignId, albumId});
      if (!this.isCurrent()) return;
      if (!done.removed) {
        await this.refresh();
        if (this.isCurrent()) this.onMessage(VotesAdminAlbums.t("not_removed"), true);
        return;
      }
      this.drop(albumId);
      this.onMessage("", false);
    } catch (error) { if (this.isCurrent()) this.onMessage(App.errorText(error), true); }
  }

  drop(albumId) {
    this.rows.get(albumId).remove();
    this.rows.delete(albumId);
  }

  /** Remet la liste d'accord avec les albums en lice lus sur le serveur, sans toucher aux lignes inchangées. */
  async refresh() {
    const view = await App.api.get("/api/votes/campaign", {id: this.campaignId});
    if (!this.isCurrent()) return;
    const kept = new Set(view.albums.map(album => album.id));
    [...this.rows.keys()].filter(id => !kept.has(id)).forEach(id => this.drop(id));
    view.albums.forEach(album => this.show(album));
  }

  async add(found) {
    try {
      const album = await App.api.post("/api/votes/admin/album/add", {id: this.campaignId, subsonicAlbumId: found.id});
      if (!this.isCurrent()) return;
      this.show(album);
      this.onMessage("", false);
    } catch (error) { if (this.isCurrent()) this.onMessage(App.errorText(error), true); }
  }

  async search() {
    const query = this.input.value.trim();
    if (!query) return;
    try {
      const data = await App.api.get("/api/search", {q: query});
      if (!this.isCurrent()) return;
      App.append(App.clear(this.results), data.albums.length ? data.albums.map(album => this.result(album))
        : App.el("li.muted", {text: VotesAdminAlbums.t("no_result")}));
    } catch (error) { if (this.isCurrent()) this.onMessage(App.errorText(error), true); }
  }

  result(album) {
    return App.el("li.votes-admin-result", {},
      App.cover(album.coverId, 40),
      App.el("span.votes-admin-album-name", {}, App.el("strong", {text: album.name}),
        App.el("span.muted", {text: album.artist + (album.year ? " · " + album.year : "")})),
      App.el("button", {type: "button", text: VotesAdminAlbums.t("add"), onclick: () => this.add(album)}));
  }
}
