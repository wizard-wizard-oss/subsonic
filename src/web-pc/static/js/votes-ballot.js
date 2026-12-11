"use strict";
/* « Mon top N » : ajout et retrait d'albums, brouillon local, validation. Seul « Valider » écrit sur le serveur ;
   un top incomplet est refusé ici, sans appel réseau. Chaque changement ne redessine que la liste du top. */
class VotesBallot {
  /** view : réponse de /api/votes/campaign ; start : fiches du top de départ (startAlbums) ; catalogue : fiches connues
      (identifiant -> fiche), complété par la grille ; onChange(picks) : la grille met à jour ses cartes. */
  constructor(view, start, catalogue, onChange, onSaved) {
    this.campaign = view.campaign;
    this.size = view.campaign.topSize;
    this.rankPoints = view.rankPoints;
    this.albums = catalogue;
    start.forEach(album => catalogue.set(album.id, album));
    this.picks = start.map(album => album.id);
    this.onChange = onChange;
    this.onSaved = onSaved;
    this.list = App.el("ol.votes-top-list");
    this.message = App.el("p.votes-message", {role: "status"});
    this.button = App.el("button.primary.votes-validate", {type: "button", text: App.t("votes.validate"),
                                                   onclick: () => this.validate()});
    this.root = App.el("section.votes-top", {},
      App.el("h2", {text: App.t("votes.my_top", {count: this.size})}),
      App.el("p.muted", {text: App.t("votes.top_hint")}), this.list, this.message, this.button);
    this.drawList();
    if (VotesUI.takeFullNotice(this.campaign.id)) this.say(App.t("votes.top_full", {count: this.size}));
  }

  /** Fiches du top de départ, dans l'ordre : celles du vote enregistré (il l'emporte) ; sinon celles du brouillon,
      lues par identifiants (il peut citer des albums pas encore affichés), sans ceux qui ne sont plus en lice. */
  static async startAlbums(view) {
    if (view.ballot) return view.ballot.albums;
    const ids = [...new Set(VotesUI.draft(view.campaign.id))].slice(0, view.campaign.topSize);
    if (!ids.length) return [];
    const found = new Map((await VotesUI.albumsByIds(view.campaign.id, ids)).albums.map(album => [album.id, album]));
    return ids.filter(id => found.has(id)).map(id => found.get(id));
  }

  has(albumId) { return this.picks.includes(albumId); }

  /** Clic sur un album : classé, il sort du top ; sinon il prend la place suivante, s'il en reste une. */
  toggle(albumId) {
    if (this.has(albumId)) this.picks = this.picks.filter(id => id !== albumId);
    else if (this.picks.length >= this.size) return this.say(App.t("votes.top_full", {count: this.size}));
    else this.picks = [...this.picks, albumId];
    this.say("");
    VotesUI.saveDraft(this.campaign.id, this.picks);
    this.drawList();
    this.onChange(this.picks);
  }

  say(text) { this.message.textContent = text; }

  drawList() {
    const slots = Array.from({length: this.size}, (unused, index) => this.picks[index] === undefined
      ? this.emptySlot(index) : this.item(this.albums.get(this.picks[index]), index));
    App.append(App.clear(this.list), slots);
  }

  emptySlot(index) {
    return App.el("li.votes-top-empty", {}, App.el("span.votes-top-rank", {text: App.t("votes.rank", {rank: index + 1})}),
      App.el("span.muted", {text: App.t("votes.empty_slot")}));
  }

  item(album, index) {
    return App.el("li.votes-top-item", {dataset: {albumId: album.id}},
      App.el("button.votes-top-entry", {type: "button", title: App.t("votes.remove", {title: album.title}),
                                        onclick: () => this.toggle(album.id)},
        App.el("span.votes-top-rank", {text: App.t("votes.rank", {rank: index + 1})}),
        VotesUI.cover(this.campaign.id, album, 40),
        App.el("span.votes-top-album", {}, App.el("strong", {text: album.title}), App.el("span.muted", {text: album.artist})),
        App.el("span.votes-top-points", {text: App.plural("votes.points", this.rankPoints[index])})), App.el("div.votes-top-actions.album-inline-actions", {}, ...Views.albumCardActions(VotesUI.libraryAlbum(album), true)));
  }

  async validate() {
    const missing = this.size - this.picks.length;
    if (missing > 0) return this.say(App.plural("votes.missing", missing, {size: this.size}));
    this.button.disabled = true;
    try {
      await App.api.post("/api/votes/ballot", {campaignId: this.campaign.id, albumIds: this.picks});
      VotesUI.clearDraft(this.campaign.id);
      this.say(App.t("votes.saved"));
      this.onSaved();
    } catch (error) {
      this.say(App.errorText(error));
    } finally {
      this.button.disabled = false;
    }
  }
}
