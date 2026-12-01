"use strict";
/* Grille des albums en lice d'une campagne, lue par pages au serveur (« Afficher plus » ajoute la suivante sous les
   précédentes) avec une recherche titre/artiste : après une courte pause de saisie, seule la grille est relue depuis
   le début ; une réponse dépassée par une requête plus récente est ignorée. Chaque fiche lue entre dans `catalogue`
   (identifiant -> fiche), partagé avec « Mon top N ». */
class VotesGrid {
  /** options : campaignId ; searchMax (longueur maximale d'une recherche, limite du serveur) ; catalogue (Map) ;
      onPick(albumId), ou null pour une consultation seule (campagne pas encore ouverte) ; isCurrent(). */
  constructor({campaignId, searchMax, catalogue, onPick, isCurrent}) {
    Object.assign(this, {campaignId, catalogue, onPick, isCurrent});
    this.cards = new Map();
    this.picks = [];
    this.query = "";
    this.loaded = 0;          // albums de la recherche courante déjà affichés : début de la page suivante
    this.ticket = 0;          // numéro de la dernière requête ; une réponse plus ancienne est ignorée
    this.root = this.build(searchMax);
    this.load(true);
  }

  static t(key, params) { return App.t("votes." + key, params); }

  build(searchMax) {
    const el = App.el, t = VotesGrid.t;
    this.input = el("input.votes-search-input", {type: "search", maxLength: searchMax, placeholder: t("search"),
      "aria-label": t("search"), oninput: () => this.typed()});
    this.count = el("p.votes-count.muted", {role: "status"});
    this.grid = el("div.votes-grid");
    this.error = el("p.page-error.votes-grid-error", {role: "alert", hidden: true});
    this.more = el("button.more.votes-more", {type: "button", text: t("more"), hidden: true, onclick: () => this.load(false)});
    return el("section.votes-candidates", {},
      el("div.votes-candidates-head", {}, el("h2", {text: t("candidates")}), this.input),
      this.count, this.grid, this.error, this.more);
  }

  /** Saisie : la recherche part après une pause, pour ne pas interroger le serveur à chaque lettre. */
  typed() {
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.search(this.input.value.trim()), VotesGrid.PAUSE_MS);
  }

  search(query) {
    if (query === this.query) return;
    this.query = query;
    this.more.hidden = true;  // la page suivante de l'ancienne recherche n'a plus de sens
    this.load(true);
  }

  /** fresh : relit depuis le début (nouvelle recherche) ; sinon ajoute la page suivante. */
  async load(fresh) {
    const ticket = ++this.ticket;
    this.more.disabled = true;
    try {
      const page = await VotesUI.albumsPage(this.campaignId, fresh ? 0 : this.loaded, this.query);
      if (ticket === this.ticket && this.isCurrent()) this.show(page, fresh);
    } catch (error) {
      if (ticket === this.ticket && this.isCurrent()) this.failed(error, fresh);
    } finally {
      if (ticket === this.ticket) this.more.disabled = false;
    }
  }

  show(page, fresh) {
    if (fresh) {
      App.clear(this.grid);
      this.cards.clear();
    }
    page.albums.forEach(album => this.add(album));
    this.loaded = page.offset + page.albums.length;
    this.count.textContent = this.countText(page.total);
    this.more.hidden = this.loaded >= page.total;
    this.error.hidden = true;
  }

  countText(total) {
    if (!this.query) return App.plural("votes.album_count", total);
    return total ? App.plural("votes.search_count", total) : VotesGrid.t("search_none");
  }

  failed(error, fresh) {
    App.append(App.clear(this.error), [App.el("span", {text: App.errorText(error) + " "}),
      App.el("button.link-button", {type: "button", text: VotesGrid.t("retry"), onclick: () => this.load(fresh)})]);
    this.error.hidden = false;
  }

  add(album) {
    this.catalogue.set(album.id, album);
    if (this.cards.has(album.id)) return;
    const card = this.card(album);
    this.cards.set(album.id, card);
    this.mark(card, album.id);
    this.grid.appendChild(card);
  }

  /** Rang des albums classés sur les cartes affichées (les cartes qui arrivent ensuite le reçoivent aussi). */
  update(picks) {
    this.picks = picks;
    this.cards.forEach((card, albumId) => this.mark(card, albumId));
  }

  mark(card, albumId) {
    const rank = this.picks.indexOf(albumId) + 1;
    card.classList.toggle("picked", rank > 0);
    card.setAttribute("aria-pressed", String(rank > 0));
    card.querySelector(".votes-card-rank").textContent = rank ? App.t("votes.rank", {rank}) : "";
  }

  card(album) {
    const el = App.el;
    return el("button.votes-card", {type: "button", disabled: !this.onPick, dataset: {albumId: album.id},
      "aria-pressed": "false", title: App.t("votes.pick", {title: album.title}),
      onclick: () => this.onPick(album.id)},
      el("span.votes-card-cover", {}, VotesUI.cover(this.campaignId, album, 170), el("span.votes-card-rank")),
      el("strong.votes-card-title", {text: album.title}),
      el("span.votes-card-artist", {text: album.artist}),
      album.year ? el("span.votes-card-year", {text: String(album.year)}) : null);
  }

  destroy() { clearTimeout(this.timer); }
}

VotesGrid.PAUSE_MS = 300;     // pause de saisie avant d'envoyer une recherche
