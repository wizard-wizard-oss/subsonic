"use strict";
/* Vote annuel des albums : brouillon du top (dans ce navigateur, par campagne), pochettes copiées dans la campagne,
   dates. Utilisé par la page de vote et par la rangée de l'accueil. */
const VotesUI = (() => {
  // Par compte et par campagne (navigateur partagé) ; App.local la range sous « pmw.votes.draft.<compte>.<campagne> ».
  const key = campaignId => "votes.draft." + App.user.id + "." + campaignId;

  /** Identifiants d'albums du brouillon, dans l'ordre du top (jamais ceux d'une autre campagne). */
  function draft(campaignId) {
    const ids = App.local.get(key(campaignId), []);
    return Array.isArray(ids) ? ids.filter(Number.isInteger) : [];
  }

  function saveDraft(campaignId, albumIds) {
    if (albumIds.length) App.local.set(key(campaignId), albumIds);
    else App.local.remove(key(campaignId));
  }

  /** Ajoute un album en fin de brouillon (sans doublon) et renvoie le brouillon. */
  function addToDraft(campaignId, albumId) {
    const ids = draft(campaignId);
    if (!ids.includes(albumId)) ids.push(albumId);
    saveDraft(campaignId, ids);
    return ids;
  }

  function clearDraft(campaignId) { App.local.remove(key(campaignId)); }

  /** Pochette copiée dans la campagne (aucun appel à Subsonic) ; case vide si l'album n'en a pas. La seule adresse de
      pochette du vote : `v` (l'album Subsonic) change l'adresse si un identifiant d'album en lice est réutilisé,
      sans quoi le cache du navigateur (un jour) montrerait l'ancienne pochette. */
  function cover(campaignId, album, size) {
    const img = App.el("img.cover", {alt: "", loading: "lazy", width: size, height: size});
    const empty = () => { img.removeAttribute("src"); img.classList.add("empty"); };
    if (album.hasCover) {
      img.src = "/api/votes/cover?" + new URLSearchParams({campaign: campaignId, album: album.id, v: album.subsonicId});
    }
    else empty();
    img.addEventListener("error", empty, {once: true});
    return img;
  }

  /** « 2026-12-31 » -> « 31 décembre 2026 » (jour civil, sans décalage de fuseau). */
  function day(iso) {
    return new Date(iso + "T12:00:00").toLocaleDateString("fr-FR", {day: "numeric", month: "long", year: "numeric"});
  }

  return {draft, saveDraft, addToDraft, clearDraft, cover, day};
})();
