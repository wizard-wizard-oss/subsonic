"use strict";
/* Classement d'une campagne, par pages du serveur : rang, pochette, points, barre, et détail des votes par rang en
   dépliant un album. Le serveur décide si le classement est visible (« à la clôture ») : la page n'affiche que ce qu'il renvoie. */
const VotesResults = (() => {
  const el = App.el, t = (key, params) => App.t("votes." + key, params);

  function rankDetails(standing) {
    return el("ul.votes-standing-details", {hidden: true}, standing.rankCounts.map((count, index) =>
      el("li", {text: App.plural("votes.rank_votes", count, {rank: index + 1})})));
  }

  function bar(points, best) {
    const fill = el("span.votes-bar-fill");
    fill.style.width = (best ? Math.round(points / best * 100) : 0) + "%";
    return el("span.votes-bar", {"aria-hidden": "true"}, fill);
  }

  /** Une ligne du classement ; le bouton ne déplie que son propre détail. */
  function standingRow(campaignId, standing, best) {
    const details = rankDetails(standing), album = standing.album;
    const toggle = el("button.votes-standing-toggle", {type: "button", "aria-expanded": "false",
      title: t("details"), "aria-label": t("details_of", {title: album.title}),
      onclick: () => {
        details.hidden = !details.hidden;
        toggle.setAttribute("aria-expanded", String(!details.hidden));
      }}, App.icon("down", 16));
    return el("li.votes-standing", {dataset: {albumId: album.id}},
      el("span.votes-standing-rank", {text: t("rank", {rank: standing.rank})}),
      VotesUI.cover(campaignId, album, 56),
      el("div.votes-standing-album", {},
        el("span.votes-standing-label", {}, el("strong", {text: album.title}), el("span.muted", {text: album.artist})),
        el("div.album-inline-actions", {}, ...Views.albumCardActions(VotesUI.libraryAlbum(album), true))),
      el("span.votes-standing-points", {text: App.plural("votes.points", standing.points)}),
      bar(standing.points, best), toggle, details);
  }

  /** Première page : liste (ou message « pas encore » / « aucun vote ») ; `best` : points du n°1, pour les barres. */
  function firstPage(data) {
    if (!data.visible) return {node: el("p.votes-results-hidden.muted", {text: t("results_hidden")})};
    if (!data.standings.length) return {node: el("p.muted", {text: t("results_empty")})};
    return {node: el("ol.votes-standings"), best: data.standings[0].points};
  }

  /** Section « Classement » par pages du serveur : « Afficher plus » ajoute la suite sous les lignes déjà là ;
      `load()` relit la première page sans toucher au reste de la page. */
  function build(campaignId, isCurrent) {
    const body = el("div.votes-results-body", {text: t("loading")});
    const more = el("button.more.votes-results-more", {type: "button", text: t("more"), hidden: true});
    const error = el("p.page-error", {role: "alert", hidden: true});
    const section = el("section.votes-results", {}, el("h2", {text: t("results")}), body, error, more);
    let shown = {}, loaded = 0, ticket = 0;
    const show = data => {
      if (data.offset === 0) App.append(App.clear(body), [(shown = firstPage(data)).node]);
      App.append(shown.node, data.standings.map(standing => standingRow(campaignId, standing, shown.best)));
      loaded = data.offset + data.standings.length;
      more.hidden = !data.visible || loaded >= data.total;
      error.hidden = true;
    };
    const failed = failure => {
      if (!loaded) body.textContent = "";
      error.textContent = App.errorText(failure);
      error.hidden = false;
    };
    const fetchPage = async offset => {
      const current = ++ticket;
      more.disabled = true;
      try {
        const data = await App.api.get("/api/votes/results", {id: campaignId, offset});
        if (isCurrent() && current === ticket) show(data);
      } catch (failure) {
        if (isCurrent() && current === ticket) failed(failure);
      } finally { more.disabled = false; }
    };
    more.onclick = () => fetchPage(loaded);
    section.load = () => fetchPage(0);
    section.load();
    return section;
  }

  return {build};
})();
