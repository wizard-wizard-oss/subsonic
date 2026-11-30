"use strict";
/* Sélecteur des éditions (campagnes, de la plus récente à la plus ancienne), paginé par le serveur :
   « Éditions plus anciennes » ajoute la page suivante à la liste sans rien redessiner d'autre. */
const VotesEditions = (() => {
  const el = App.el, t = (key, params) => App.t("votes." + key, params);

  function option(campaign) {
    return el("option", {value: String(campaign.id), text: campaign.title});
  }

  /** selectedId : campagne affichée ; isCurrent() : la page est-elle toujours à l'écran ? */
  function build(selectedId, isCurrent) {
    const select = el("select.votes-editions-select", {"aria-label": t("editions"),
      onchange: () => { if (select.value) location.hash = "#/votes/" + select.value; }},
      el("option", {value: "", text: t("choose_edition")}));
    const more = el("button.link-button.votes-editions-more", {type: "button", text: t("editions_more"), hidden: true});
    const error = el("p.page-error", {role: "alert", hidden: true});
    const root = el("div.votes-editions", {hidden: true},
      el("label", {}, el("span", {text: t("editions")}), select), more, error);
    let before = null;
    const fetchPage = async () => {
      more.disabled = true;
      try {
        const data = await App.api.get("/api/votes/editions", before === null ? undefined : {before});
        if (!isCurrent()) return;
        App.append(select, data.campaigns.map(option));
        select.value = String(selectedId || "");
        if (select.selectedIndex < 0) select.selectedIndex = 0;      // édition affichée pas encore dans la liste
        root.hidden = select.options.length < 2;
        before = data.nextBefore;
        more.hidden = before === null;
        error.hidden = true;
      } catch (failure) {
        if (!isCurrent()) return;
        error.textContent = App.errorText(failure);
        error.hidden = false;
      } finally {
        more.disabled = false;
      }
    };
    more.onclick = fetchPage;
    fetchPage();
    return root;
  }

  return {build};
})();
