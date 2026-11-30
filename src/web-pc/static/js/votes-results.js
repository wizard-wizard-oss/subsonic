"use strict";
/* Classement d'une campagne : rang, pochette, points, barre, et détail des votes par rang en dépliant un album.
   Le serveur décide si le classement est visible (« à la clôture ») : la page n'affiche que ce qu'il renvoie. */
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
      el("span.votes-standing-album", {}, el("strong", {text: album.title}), el("span.muted", {text: album.artist})),
      el("span.votes-standing-points", {text: App.plural("votes.points", standing.points)}),
      bar(standing.points, best), toggle, details);
  }

  function standingsList(data) {
    if (!data.visible) return el("p.votes-results-hidden.muted", {text: t("results_hidden")});
    if (!data.standings.length) return el("p.muted", {text: t("results_empty")});
    const best = data.standings[0].points;
    return el("ol.votes-standings", {}, data.standings.map(standing => standingRow(data.campaign.id, standing, best)));
  }

  /** Section « Classement » ; elle se charge seule et `load()` la recharge sans toucher au reste de la page. */
  function build(campaignId, isCurrent) {
    const body = el("div.votes-results-body", {text: t("loading")});
    const section = el("section.votes-results", {}, el("h2", {text: t("results")}), body);
    section.load = async () => {
      try {
        const data = await App.api.get("/api/votes/results", {id: campaignId});
        if (isCurrent()) App.append(App.clear(body), [standingsList(data)]);
      } catch (error) {
        if (isCurrent()) App.append(App.clear(body), [el("p.page-error", {role: "alert", text: App.errorText(error)})]);
      }
    };
    section.load();
    return section;
  }

  return {build};
})();
