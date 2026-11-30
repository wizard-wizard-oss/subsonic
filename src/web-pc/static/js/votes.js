"use strict";
/* Page Votes : #/votes (campagne en cours, ou la dernière clôturée) et #/votes/<id> (une édition).
   Campagne ouverte : grille des albums en lice et « Mon top N » ; close : classement. La taille du top, les points
   et les autres limites viennent du serveur. Un clic ne met à jour que les cartes et le top, jamais toute la page. */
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
      if (this.isCurrent()) this.show(view);
    } catch (error) {
      if (!this.isCurrent()) return;
      App.append(App.clear(this.main), [App.el("p.page-error", {role: "alert", text: App.errorText(error)}),
        App.el("button", {type: "button", text: App.t("votes.retry"), onclick: () => this.render()})]);
    }
  }

  show(view) {
    const isCurrent = () => this.isCurrent(), campaign = view.campaign;
    if (!campaign) {
      App.append(App.clear(this.main), [App.el("h1", {text: App.t("votes.title")}),
        App.el("p.muted", {text: App.t("votes.none")}), VotesPage.adminLink(), VotesEditions.build(null, isCurrent)]);
      return;
    }
    App.append(App.clear(this.main), [App.el("div.votes-page", {}, this.head(view), this.body(view),
      VotesEditions.build(campaign.id, isCurrent))]);
  }

  head(view) {
    return App.el("header.votes-head", {},
      App.el("h1", {text: view.campaign.title}),
      App.el("p.votes-dates.muted", {text: VotesPage.statusText(view)}),
      App.el("p.votes-voters.muted", {text: App.plural("votes.voters", view.voters)}), VotesPage.adminLink());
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
  body(view) {
    const results = () => VotesResults.build(view.campaign.id, () => this.isCurrent());
    if (view.status === "open") return this.voting(view, results());
    if (view.status === "closed") return results();
    return this.grid(view, null).root;
  }

  voting(view, results) {
    let grid = null;
    const ballot = new VotesBallot(view, picks => grid.update(picks), () => results.load());
    grid = this.grid(view, albumId => ballot.toggle(albumId));
    grid.update(ballot.picks);
    return App.el("div.votes-voting", {}, App.el("div.votes-layout", {}, grid.root, ballot.root), results);
  }

  /** Grille des albums en lice ; onPick null : consultation seule (campagne pas encore ouverte). */
  grid(view, onPick) {
    const cards = new Map(view.albums.map(album => [album.id, this.card(view.campaign.id, album, onPick)]));
    const root = App.el("section.votes-candidates", {}, App.el("h2", {text: App.t("votes.candidates")}),
      App.el("div.votes-grid", {}, [...cards.values()]));
    const update = picks => cards.forEach((card, albumId) => {
      const rank = picks.indexOf(albumId) + 1;
      card.classList.toggle("picked", rank > 0);
      card.setAttribute("aria-pressed", String(rank > 0));
      card.querySelector(".votes-card-rank").textContent = rank ? App.t("votes.rank", {rank}) : "";
    });
    return {root, update};
  }

  card(campaignId, album, onPick) {
    return App.el("button.votes-card", {type: "button", disabled: !onPick, dataset: {albumId: album.id},
      "aria-pressed": "false", title: App.t("votes.pick", {title: album.title}),
      onclick: () => onPick(album.id)},
      App.el("span.votes-card-cover", {}, VotesUI.cover(campaignId, album, 170), App.el("span.votes-card-rank")),
      App.el("strong.votes-card-title", {text: album.title}),
      App.el("span.votes-card-artist", {text: album.artist}),
      album.year ? App.el("span.votes-card-year", {text: String(album.year)}) : null);
  }

  destroy() { this.destroyed = true; }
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
