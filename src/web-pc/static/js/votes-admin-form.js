"use strict";
/* Formulaire d'une campagne (#/votes/admin/<id>, ou « new » pour une nouvelle) : réglages, albums en lice, boutons
   Enregistrer / Ouvrir / Clôturer / Rouvrir. Les tailles de top et les visibilités viennent des limites du serveur.
   Après chaque action, seuls l'état, les boutons et le verrou de la taille sont remis à jour. */
class VotesAdminForm {
  constructor(main, route) {
    this.main = main;
    this.route = route;
    this.id = route.id === "new" ? null : Number(route.id);
    this.destroyed = false;
  }

  static t(key, params) { return App.t("votes.admin." + key, params); }

  isCurrent() { return !this.destroyed && !this.route.stale; }

  destroy() { this.destroyed = true; }

  async render() {
    this.main.textContent = App.t("votes.loading");
    try {
      const view = await App.api.get("/api/votes/campaign", this.id ? {id: this.id} : undefined);
      if (!this.isCurrent()) return;
      if (this.id && !view.campaign) throw new ApiError(400, "votes.unknown_campaign");
      // Sans identifiant, le serveur renvoie la campagne en cours : on n'en garde que les limites.
      this.build(this.id ? view : {campaign: null, albumCount: 0, voters: 0, status: null, limits: view.limits});
    } catch (error) {
      if (this.isCurrent()) App.append(App.clear(this.main), App.el("p.page-error", {role: "alert", text: App.errorText(error)}));
    }
  }

  option(value, text) { return App.el("option", {value: String(value), text}); }

  field(label, input) { return App.el("label.votes-admin-field", {}, App.el("span", {text: label}), input); }

  build(view) {
    const t = VotesAdminForm.t, limits = view.limits, campaign = view.campaign || {};
    this.title = App.el("input.votes-admin-title", {type: "text", maxLength: limits.titleMax, value: campaign.title || ""});
    this.year = App.el("input.votes-admin-year", {type: "number", value: String(campaign.year || new Date().getFullYear())});
    this.topSize = App.el("select.votes-admin-top-size", {}, limits.topSizes.map(size => this.option(size, size)));
    this.topSize.value = String(campaign.topSize || limits.defaultTopSize);
    this.opens = App.el("input.votes-admin-opens", {type: "date", value: campaign.opensOn || ""});
    this.closes = App.el("input.votes-admin-closes", {type: "date", value: campaign.closesOn || ""});
    this.visibility = App.el("select.votes-admin-visibility", {}, limits.visibilities.map(name => this.option(name, t("visibility_" + name))));
    this.visibility.value = campaign.resultsVisibility || limits.defaultVisibility;
    this.state = App.el("p.votes-admin-state");
    this.message = App.el("p.votes-admin-message", {role: "status"});
    const form = App.el("form.votes-admin-form", {onsubmit: event => { event.preventDefault(); this.save(); }},
      this.state, this.field(t("title"), this.title), this.field(t("year"), this.year),
      this.field(t("top_size"), this.topSize), this.field(t("opens"), this.opens), this.field(t("closes"), this.closes),
      this.field(t("visibility"), this.visibility), this.buttons(), this.message);
    App.append(App.clear(this.main), [App.el("div.votes-admin", {}, App.el("a", {href: "#/votes/admin", text: t("back")}),
      App.el("h1", {text: campaign.title || t("new")}), form,
      this.id ? new VotesAdminAlbums(this.id, view.albumCount, () => this.isCurrent(), (text, error) => this.say(text, error)).root : null)]);
    this.apply(view);
  }

  buttons() {
    const t = VotesAdminForm.t, action = (name, path) => App.el("button.votes-admin-" + name, {type: "button", text: t(name),
      onclick: () => this.act(path)});
    this.open = action("open", "open");
    this.close = action("close", "close");
    this.reopen = action("reopen", "reopen");
    this.save_ = App.el("button.votes-admin-save", {type: "submit", text: t("save")});
    return App.el("div.votes-admin-buttons", {}, this.save_, this.open, this.close, this.reopen);
  }

  say(text, error) {
    this.message.textContent = text;
    this.message.classList.toggle("page-error", Boolean(error));
  }

  /** État, boutons utiles et verrou de la taille du top (dès qu'un vote existe), d'après la réponse du serveur. */
  apply(view) {
    const campaign = view.campaign;
    this.state.textContent = campaign ? VotesAdminForm.t("state_" + view.status) : "";
    this.open.hidden = !campaign || campaign.state !== "draft";
    this.close.hidden = !campaign || campaign.state !== "open" || view.status === "closed";
    this.reopen.hidden = !campaign || view.status !== "closed";
    this.topSize.disabled = view.voters > 0;
  }

  values() {
    return {title: this.title.value, year: Number(this.year.value), topSize: Number(this.topSize.value),
      opensOn: this.opens.value, closesOn: this.closes.value, resultsVisibility: this.visibility.value};
  }

  async save() {
    await this.run(async () => {
      if (!this.id) {
        const created = await App.api.post("/api/votes/admin/create", this.values());
        if (this.isCurrent()) location.hash = "#/votes/admin/" + created.id;
        return false;
      }
      await App.api.post("/api/votes/admin/update", Object.assign({id: this.id}, this.values()));
      return VotesAdminForm.t("saved");
    });
  }

  act(path) {
    const body = path === "reopen" ? {id: this.id, closesOn: this.closes.value} : {id: this.id};
    return this.run(async () => {
      await App.api.post("/api/votes/admin/" + path, body);
      return VotesAdminForm.t("done_" + path);
    });
  }

  /** Lance une action ; elle renvoie le texte de succès (ou false : rien à dire), puis l'état est relu. */
  async run(action) {
    this.main.querySelectorAll(".votes-admin-buttons button").forEach(button => { button.disabled = true; });
    try {
      const done = await action();
      if (!this.isCurrent() || done === false) return;
      this.apply(await App.api.get("/api/votes/campaign", {id: this.id}));
      this.say(done, false);
    } catch (error) {
      if (this.isCurrent()) this.say(App.errorText(error), true);
    } finally {
      this.main.querySelectorAll(".votes-admin-buttons button").forEach(button => { button.disabled = false; });
    }
  }
}
