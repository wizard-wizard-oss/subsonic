"use strict";
/* Administration des votes annuels : #/votes/admin (liste des campagnes) et #/votes/admin/<id> (formulaire).
   Monté par Views.votes quand la route est « admin » ; réservé aux administrateurs (le serveur refuse aussi). */
class VotesAdminList {
  constructor(main, route) {
    this.main = main;
    this.route = route;
    this.before = null;
  }

  isCurrent() { return !this.destroyed && !this.route.stale; }

  destroy() { this.destroyed = true; }

  render() {
    const t = VotesAdminForm.t;
    this.list = App.el("ul.votes-admin-list");
    this.more = App.el("button.link-button", {type: "button", text: App.t("votes.editions_more"), hidden: true,
      onclick: () => this.load()});
    this.error = App.el("p.page-error", {role: "alert", hidden: true});
    App.append(App.clear(this.main), [App.el("div.votes-admin", {}, App.el("h1", {text: t("list_title")}),
      App.el("a.votes-admin-new", {href: "#/votes/admin/new", text: t("new")}), this.list, this.more, this.error)]);
    return this.load();
  }

  row(campaign) {
    return App.el("li.votes-admin-row", {}, App.el("a", {href: "#/votes/admin/" + campaign.id, text: campaign.title}),
      App.el("span.muted", {text: campaign.year}),
      App.el("span.votes-admin-state", {text: VotesAdminForm.t("state_" + campaign.status)}));
  }

  async load() {
    this.more.disabled = true;
    try {
      const data = await App.api.get("/api/votes/editions", this.before === null ? undefined : {before: this.before});
      if (!this.isCurrent()) return;
      App.append(this.list, data.campaigns.map(campaign => this.row(campaign)));
      this.before = data.nextBefore;
      this.more.hidden = this.before === null;
      this.error.hidden = true;
    } catch (error) {
      if (!this.isCurrent()) return;
      this.error.textContent = App.errorText(error);
      this.error.hidden = false;
    } finally { this.more.disabled = false; }
  }
}

const VotesAdmin = {
  page: null,
  render(main, route) {
    if (!App.user.isAdmin) {
      this.page = null;
      return App.append(App.clear(main), [App.el("p.votes-admin-forbidden.page-error", {role: "alert",
        text: VotesAdminForm.t("forbidden")})]);
    }
    this.page = route.id ? new VotesAdminForm(main, route) : new VotesAdminList(main, route);
    return this.page.render();
  },
  destroy() {
    if (this.page) this.page.destroy();
    this.page = null;
  },
};
