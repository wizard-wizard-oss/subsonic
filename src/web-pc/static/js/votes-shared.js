"use strict";
/* Vote annuel des albums : brouillon du top (dans ce navigateur, par campagne), pochettes copiées dans la campagne,
   lecture paginée des albums en lice, dates. Utilisé par la page de vote, l'administration et la rangée de l'accueil. */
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

  let fullNotice = null;   // campagne dont le top était déjà complet lors d'un ajout depuis l'accueil

  /** Ajoute un album en fin de brouillon (sans doublon). Si le top de `size` albums est déjà complet, rien n'est
      ajouté, la page de vote le dira une fois à l'arrivée (takeFullNotice), et la réponse est false. */
  function addToDraft(campaignId, albumId, size) {
    const ids = draft(campaignId);
    if (ids.includes(albumId)) return true;
    if (ids.length >= size) {
      fullNotice = campaignId;
      return false;
    }
    saveDraft(campaignId, [...ids, albumId]);
    return true;
  }

  /** Vrai une seule fois après un ajout refusé (top complet) pour cette campagne. */
  function takeFullNotice(campaignId) {
    const full = fullNotice === campaignId;
    fullNotice = null;
    return full;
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

  /** Une page des albums en lice ({albums, total, offset, pageSize}), triée par le serveur (artiste, titre) ;
      `query` filtre titre et artiste. */
  function albumsPage(campaignId, offset, query) {
    return App.api.get("/api/votes/albums", {campaign: campaignId, offset, q: query || ""});
  }

  /** Fiches de quelques albums en lice (au plus la taille du top), par identifiants ; les autres sont ignorés. */
  function albumsByIds(campaignId, ids) {
    return App.api.get("/api/votes/albums", {campaign: campaignId, ids: ids.join(",")});
  }

  /** « 2026-12-31 » -> « 31 décembre 2026 » (jour civil, sans décalage de fuseau). */
  function day(iso) {
    return new Date(iso + "T12:00:00").toLocaleDateString("fr-FR", {day: "numeric", month: "long", year: "numeric"});
  }

  return {draft, saveDraft, addToDraft, takeFullNotice, clearDraft, cover, albumsPage, albumsByIds, day};
})();
