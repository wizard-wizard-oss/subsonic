"use strict";
/* Suggestions locales communes aux fiches artiste et album. */
class SimilarArtists {
  constructor(id, route, artistName) {
    this.id = id;
    this.route = route;
    this.expanded = false;
    const title = artistName ? App.t("artist.similar_to", {name: artistName}) : App.t("artist.similar");
    this.content = App.el("div", {"aria-live": "polite"});
    this.root = App.el("section.similar", {}, Views.heading(title), this.content);
  }

  async load() {
    if (this.route.stale) return;
    App.append(App.clear(this.content), [App.el("p.muted", {text: App.t("artist.similar_loading")})]);
    let page;
    try { page = await App.api.get("/api/artist/similar", {id: this.id}); }
    catch (error) {
      if (!this.route.stale) this.retry();
      return;
    }
    if (this.route.stale) return;
    if (page.artists.length) this.showArtists(page.artists);
    else if (!page.complete) this.retry();
    else App.append(App.clear(this.content), [App.el("p.muted", {text: App.t("artist.similar_empty")})]);
  }

  retry() {
    App.append(App.clear(this.content), [
      App.el("p.muted", {text: App.t("artist.similar_unavailable")}),
      App.el("button", {type: "button", text: App.t("artist.similar_retry"), onclick: () => this.load()})
    ]);
  }

  showArtists(artists) {
    this.list = App.el("div.chips.big.similar-chips", {id: "similar-artists-list"}, artists.map(artist =>
      App.el("a.chip", {href: "#/artist/" + encodeURIComponent(artist.id),
        title: (artist.sourceKeys || []).map(key => App.t(key)).join(" · ")}, artist.name,
        artist.albumCount ? App.el("span.chip-count", {text: " " + artist.albumCount}) : null)));
    this.more = App.el("button.link-button.similar-more", {type: "button",
      "aria-controls": this.list.id, onclick: () => this.toggle()});
    App.append(App.clear(this.content), [this.list, this.more]);
    this.updateRows();
    document.fonts?.ready.then(() => {
      if (!this.route.stale) this.updateRows();
    });
    if (window.ResizeObserver) {
      let width;
      this.observer = new ResizeObserver(([entry]) => {
        if (width === entry.contentRect.width) return;
        width = entry.contentRect.width;
        this.updateRows();
      });
      this.observer.observe(this.list);
    }
  }

  updateRows() {
    const chips = Array.from(this.list.children);
    chips.forEach(chip => { chip.hidden = false; });
    const overflow = this.firstChipAfterTwoRows(chips);
    this.more.hidden = overflow === -1;
    this.more.textContent = App.t(this.expanded ? "artist.similar_less" : "artist.similar_more");
    this.more.setAttribute("aria-expanded", String(this.expanded));
    if (overflow !== -1 && !this.expanded) chips.slice(overflow).forEach(chip => { chip.hidden = true; });
  }

  firstChipAfterTwoRows(chips) {
    // Avec le retour à la ligne, le nombre de pastilles visibles dépend de leur texte et de la largeur.
    let rows = 0, previousTop;
    return chips.findIndex(chip => {
      const top = chip.offsetTop;
      if (top !== previousTop) rows++;
      previousTop = top;
      return rows > 2;
    });
  }

  toggle() {
    const next = this.list.querySelector(".chip[hidden]");
    this.expanded = !this.expanded;
    this.updateRows();
    if (next && this.expanded) next.focus();
  }

  destroy() {
    if (this.observer) this.observer.disconnect();
  }
}
