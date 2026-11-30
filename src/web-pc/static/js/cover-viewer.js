"use strict";
/* Pochette en grand : un clic sur la pochette de la page album ouvre l'image dans une fenêtre (Échap ou clic à côté ferme). */

const CoverViewer = (() => {
  const el = App.el;
  const BIG = 1200;          // côté demandé à Subsonic (il réduit si l'original est plus petit)

  /** Ouvre la pochette de coverId ; title sert de titre à la fenêtre et de texte alternatif. */
  function open(coverId, title) {
    const image = el("img.cover-big", {src: App.coverUrl(coverId, BIG), alt: title});
    const box = Dialogs.open(title, el("div.cover-viewer", {}, image));
    box.classList.add("dialog-cover");
  }

  /** Rend la pochette cliquable (loupe au survol, Entrée au clavier) ; currentId() donne la pochette à ouvrir. */
  function enable(image, currentId, title) {
    image.classList.add("zoomable");
    image.tabIndex = 0;
    image.setAttribute("role", "button");
    image.title = App.t("cover.enlarge");
    const show = () => open(currentId(), title);
    image.addEventListener("click", show);
    image.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); show(); } });
  }

  return {open, enable};
})();
