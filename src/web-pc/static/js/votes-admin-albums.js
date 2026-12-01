"use strict";
/* Albums en lice d'une campagne (écran d'administration) : liste lue par pages au serveur (« Afficher plus »), avec
   retrait, nombre d'albums, recherche dans la bibliothèque et ajout. Le serveur écarte les doublons ; la liste, indexée
   par identifiant, n'affiche jamais deux fois un album. Chaque action ne met à jour que la liste et son nombre. */
class VotesAdminAlbums {
  /** albumCount : albums en lice (vue de campagne) ; onMessage(texte, erreur) : zone de message de l'écran, à côté des
      boutons ; isCurrent() : page toujours affichée ? */
  constructor(campaignId, albumCount, isCurrent, onMessage) {
    this.campaignId = campaignId;
    this.isCurrent = isCurrent;
    this.onMessage = onMessage;
    this.rows = new Map();
    this.paged = new Set();
    this.offset = 0;          // début de la page suivante (les albums retirés des pages lues décalent la suite)
    this.list = App.el("ul.votes-admin-album-list");
    this.count = App.el("p.votes-admin-album-count.muted");
    this.more = App.el("button.more.votes-admin-albums-more", {type: "button", text: App.t("votes.more"), hidden: true,
      onclick: () => this.load()});
    this.results = App.el("ul.votes-admin-results");
    this.input = App.el("input.votes-admin-search-input", {type: "search", maxLength: 100,
      "aria-label": VotesAdminAlbums.t("search")});
    this.root = App.el("section.votes-admin-albums", {}, App.el("h2", {text: VotesAdminAlbums.t("albums")}), this.count,
      this.list, this.more,
      App.el("form.votes-admin-search", {onsubmit: event => { event.preventDefault(); this.search(); }}, this.input,
        App.el("button.votes-admin-search-button", {type: "submit", text: VotesAdminAlbums.t("search_button")})),
      this.results);
    this.showCount(albumCount);
    this.load();
  }

  static t(key, params) { return App.t("votes.admin." + key, params); }

  /** paged : l'album vient d'une page de la liste (il compte dans `offset`), pas d'un ajout. */
  show(album, paged = false) {
    if (paged) this.paged.add(album.id);
    if (this.rows.has(album.id)) return;
    const row = App.el("li.votes-admin-album", {dataset: {albumId: album.id}},
      VotesUI.cover(this.campaignId, album, 40),
      App.el("span.votes-admin-album-name", {}, App.el("strong", {text: album.title}), App.el("span.muted", {text: album.artist})),
      App.el("button", {type: "button", text: VotesAdminAlbums.t("remove"), onclick: () => this.remove(album.id)}));
    this.rows.set(album.id, row);
    this.list.appendChild(row);
  }

  showCount(total) { this.count.textContent = App.plural("votes.album_count", total); }

  /** Page suivante de la liste, ajoutée sous les lignes déjà là. */
  async load() {
    this.more.disabled = true;
    try {
      const page = await VotesUI.albumsPage(this.campaignId, this.offset, "");
      if (!this.isCurrent()) return;
      page.albums.forEach(album => this.show(album, true));
      this.offset = page.offset + page.albums.length;
      this.more.hidden = this.offset >= page.total;
    } catch (error) { if (this.isCurrent()) this.onMessage(App.errorText(error), true); }
    finally { this.more.disabled = false; }
  }

  /** Relit la liste depuis la première page et le nombre d'albums (après un changement fait ailleurs). */
  async reload() {
    [...this.rows.keys()].forEach(id => this.drop(id));
    this.offset = 0;
    await Promise.all([this.load(), this.refreshCount()]);
  }

  async refreshCount() {
    const view = await App.api.get("/api/votes/campaign", {id: this.campaignId});
    if (this.isCurrent()) this.showCount(view.albumCount);
  }

  /** Retrait ; si le serveur n'a rien retiré (album déjà retiré ailleurs), la liste affichée est relue. */
  async remove(albumId) {
    try {
      const done = await App.api.post("/api/votes/admin/album/remove", {id: this.campaignId, albumId});
      if (!this.isCurrent()) return;
      if (!done.removed) {
        await this.reload();
        if (this.isCurrent()) this.onMessage(VotesAdminAlbums.t("not_removed"), true);
        return;
      }
      if (this.paged.has(albumId)) this.offset -= 1;
      this.drop(albumId);
      this.onMessage("", false);
      await this.refreshCount();
    } catch (error) { if (this.isCurrent()) this.onMessage(App.errorText(error), true); }
  }

  drop(albumId) {
    this.rows.get(albumId).remove();
    this.rows.delete(albumId);
    this.paged.delete(albumId);
  }

  async add(found) {
    try {
      const album = await App.api.post("/api/votes/admin/album/add", {id: this.campaignId, subsonicAlbumId: found.id});
      if (!this.isCurrent()) return;
      this.show(album);
      this.onMessage("", false);
      await this.refreshCount();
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
