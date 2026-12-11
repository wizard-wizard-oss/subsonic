"use strict";
/* Rangée d'invitation au vote annuel sur l'accueil : « vote » (rangée de pochettes), « voted » et « closed »
   (encadrés), « none » (aucun nœud). Une erreur n'abîme que cette rangée. Dépend de VotesUI (votes-shared.js). */
class HomeVotes {
  constructor(page) {
    this.page = page;
    this.node = null;
    this.rail = null;
  }

  async load() {
    this.clear();
    try {
      const state = await App.api.get("/api/home/votes");
      if (this.page.current()) this.show(state);
    } catch (error) {
      if (this.page.current()) this.failed(error);
    }
  }

  clear() {
    if (this.rail) this.rail.destroy();
    if (this.node) this.node.remove();
    this.rail = this.node = null;
  }

  destroy() { this.clear(); }

  /** Sous le bloc de reprise, avant les autres rangées. */
  place(node, rail = null) {
    HomeSections.attach(node, "votes", App.t("votes.title"));
    this.page.resume.root.after(node);
    this.node = node;
    this.rail = rail;
  }

  show(state) {
    if (state.kind === "vote") this.vote(state);
    else if (state.kind === "voted") this.box(state, "voted");
    else if (state.kind === "closed") this.box(state, "closed");
  }

  failed(error) {
    const rail = new AlbumRail(App.t("votes.title"), {className: ".home-votes"});
    rail.error(error, () => this.load());
    this.place(rail.root, rail);
  }

  meta(state) {
    return [App.plural("votes.home.days_left", state.daysLeft), App.plural("votes.voters", state.voters)].join(" · ");
  }

  vote(state) {
    const campaign = state.campaign, href = "#/votes/" + campaign.id;
    const rail = new AlbumRail(App.t("votes.home.title", {title: campaign.title}), {href, className: ".home-votes"});
    rail.append(state.candidates.map(album => this.card(campaign, album)));
    rail.root.querySelector(".home-rail-controls").prepend(
      App.el("a.button.votes-home-vote", {href, text: App.t("votes.home.vote")}));
    rail.root.querySelector(".home-rail-head").after(App.el("p.votes-home-meta.muted", {text: this.meta(state)}));
    this.place(rail.root, rail);
  }

  /** « + » : ajoute l'album au brouillon (sauf top déjà complet, que la page de vote signalera) et y mène. */
  card(campaign, album) {
    const label = App.t("votes.home.add", {title: album.title});
    const add = App.setIcon(App.el("button.votes-home-add", {type: "button", title: label, "aria-label": label,
      onclick: () => {
        VotesUI.addToDraft(campaign.id, album.id, campaign.topSize);
        location.hash = "#/votes/" + campaign.id;
      }}), "plus", 18);
    return App.el("article.votes-home-card", {},
      App.el("div.votes-home-cover", {}, VotesUI.cover(campaign.id, album, 180), add),
      App.el("div.votes-home-title", {text: album.title}),
      App.el("div.votes-home-artist.muted", {text: album.artist}));
  }

  /** Encadré compact : vote enregistré (modifiable) ou n°1 d'un vote clos (lien vers le classement). */
  box(state, kind) {
    const href = "#/votes/" + state.campaign.id, winner = state.winner;
    const lines = kind === "voted"
      ? [App.el("strong", {text: App.t("votes.home.voted")}), App.el("span.muted", {text: this.meta(state)})]
      : [App.el("span", {text: App.t("votes.home.closed", {title: state.campaign.title, album: winner.title,
        artist: winner.artist})})];
    const link = App.el("a", {href, text: App.t(kind === "voted" ? "votes.home.edit" : "votes.home.results")});
    this.place(App.el("section.home-votes.votes-home-box", {}, App.el("p", {}, ...lines), link));
  }
}
