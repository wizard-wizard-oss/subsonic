"use strict";
/* « Mon top N » : ajout et retrait d'albums, brouillon local, validation. Seul « Valider » écrit sur le serveur ;
   un top incomplet est refusé ici, sans appel réseau. Chaque changement ne redessine que la liste du top. */
class VotesBallot {
  /** view : réponse de /api/votes/campaign ; onChange(picks) : la grille met à jour ses cartes. */
  constructor(view, onChange, onSaved) {
    this.campaign = view.campaign;
    this.size = view.campaign.topSize;
    this.rankPoints = view.rankPoints;
    this.albums = new Map(view.albums.map(album => [album.id, album]));
    this.picks = this.initialPicks(view);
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

  /** Le vote enregistré l'emporte ; sinon le brouillon, sans les albums qui ne sont plus en lice. */
  initialPicks(view) {
    const source = view.ballot ? view.ballot.albumIds : VotesUI.draft(view.campaign.id);
    const known = source.filter((id, index) => this.albums.has(id) && source.indexOf(id) === index);
    return known.slice(0, this.size);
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
        App.el("span.votes-top-points", {text: App.plural("votes.points", this.rankPoints[index])})));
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
