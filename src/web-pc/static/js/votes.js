"use strict";
/* Page Votes : #/votes (campagne en cours, ou la dernière clôturée) et #/votes/<id> (une édition).
   Campagne ouverte : grille paginée des albums en lice (VotesGrid) et « Mon top N » (VotesBallot) ; close : classement.
   La taille du top, les points et les autres limites viennent du serveur. Un clic ne met à jour que les cartes et le
   top, une recherche ou « Afficher plus » que la grille, jamais toute la page. */
class VotesPage {
  constructor(main, route) {
    this.main = main;
    this.route = route;
    this.destroyed = false;
  }

  isCurrent() { return !this.destroyed && !this.route.stale; }

  async render() {
    this.main.textContent = App.t("votes.loading");
    try {
      const view = await App.api.get("/api/votes/campaign", this.route.id ? {id: this.route.id} : undefined);
      const start = view.status === "open" ? await VotesBallot.startAlbums(view) : [];
      if (this.isCurrent()) this.show(view, start);
    } catch (error) {
      if (!this.isCurrent()) return;
      App.append(App.clear(this.main), [App.el("p.page-error", {role: "alert", text: App.errorText(error)}),
        App.el("button", {type: "button", text: App.t("votes.retry"), onclick: () => this.render()})]);
    }
  }

  /** start : fiches du top de départ (campagne ouverte), lues avant d'afficher la page. */
  show(view, start) {
    const isCurrent = () => this.isCurrent(), campaign = view.campaign;
    if (!campaign) {
      App.append(App.clear(this.main), [App.el("h1", {text: App.t("votes.title")}),
        App.el("p.muted", {text: App.t("votes.none")}), VotesPage.adminLink(), VotesEditions.build(null, isCurrent)]);
      return;
    }
    App.append(App.clear(this.main), [App.el("div.votes-page", {}, this.head(view), this.body(view, start),
      VotesEditions.build(campaign.id, isCurrent))]);
  }

  head(view) {
    return App.el("header.votes-head", {},
      App.el("h1", {text: view.campaign.title}),
      App.el("p.votes-dates.muted", {text: VotesPage.statusText(view)}),
      App.el("p.votes-voters.muted", {text: App.plural("votes.voters", view.voters)}), VotesPage.adminLink(), VotesUI.randomButton(view.campaign.id, () => this.isCurrent(), view.limits.playbackParallel));
  }

  /** Lien vers l'écran d'administration, pour les admins seulement (aussi quand aucune campagne n'existe). */
  static adminLink() {
    return App.user.isAdmin ? App.el("a.votes-admin-link", {href: "#/votes/admin", text: App.t("votes.admin.link")}) : null;
  }

  static statusText(view) {
    const campaign = view.campaign;
    if (view.status === "open") return App.t("votes.open_until", {date: VotesUI.day(campaign.closesOn)});
    if (view.status === "upcoming") return App.t("votes.opens_on", {date: VotesUI.day(campaign.opensOn)});
    return App.t("votes.status_" + view.status);
  }

  /** Ouverte : vote et classement (s'il est visible) ; à venir : albums en lice ; close : classement. */
  body(view, start) {
    const results = () => VotesResults.build(view.campaign.id, () => this.isCurrent());
    if (view.status === "open") return this.voting(view, start, results());
    if (view.status === "closed") return results();
    return this.grid(view, new Map(), null).root;
  }

  voting(view, start, results) {
    const catalogue = new Map(), grid = this.grid(view, catalogue, albumId => ballot.toggle(albumId));
    const ballot = new VotesBallot(view, start, catalogue, picks => grid.update(picks), () => results.load());
    grid.update(ballot.picks);
    return App.el("div.votes-voting", {}, App.el("div.votes-layout", {}, grid.root, ballot.root), results);
  }

  /** Grille paginée des albums en lice ; onPick null : consultation seule (campagne pas encore ouverte). */
  grid(view, catalogue, onPick) {
    this.albumGrid = new VotesGrid({campaignId: view.campaign.id, searchMax: view.limits.findTextMax, catalogue, onPick,
      isCurrent: () => this.isCurrent()});
    return this.albumGrid;
  }

  destroy() {
    this.destroyed = true;
    if (this.albumGrid) this.albumGrid.destroy();
  }
}

/* L'écran d'administration (VotesAdmin, #/votes/admin) est chargé à part ; sans lui, la page de vote s'affiche. */
Views.votes = {
  page: null,
  render(main, route) {
    if (route.admin && typeof VotesAdmin !== "undefined") {
      this.page = VotesAdmin;
      return VotesAdmin.render(main, route);
    }
    this.page = new VotesPage(main, route);
    return this.page.render();
  },
  destroy() {
    if (this.page && this.page.destroy) this.page.destroy();
    this.page = null;
  },
};
