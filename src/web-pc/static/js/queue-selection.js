"use strict";
/* Titres cochés dans la file d'attente. Repérés par leur rang : un même titre peut être deux fois dans la file.
   Maj + clic coche (ou décoche) toute la plage depuis la case précédente. Un rang dont le titre a changé
   (déplacement, retrait) est décoché ; le passage au titre suivant ne touche pas aux cases. */

class QueueSelection {
  constructor(player, body, onChange) {
    this.player = player;
    this.body = body;
    this.onChange = onChange;
    this.checked = new Map();                       // rang → titre à ce rang au moment où on l'a coché
    this.anchor = -1;
    this.allBox = App.el("input.queue-select-all", {type: "checkbox", title: App.t("player.select_all"),
      "aria-label": App.t("player.select_all"), onclick: () => this.setAll(this.allBox.checked)});
  }

  get size() { return this.checked.size; }

  indexes() { return [...this.checked.keys()].sort((a, b) => a - b); }

  songs() { return this.indexes().map(i => this.player.queue[i]); }

  checkbox(i) {
    return App.el("input.queue-select", {type: "checkbox", checked: this.checked.has(i), dataset: {index: i},
      "aria-label": App.t("player.select"), onclick: event => this.click(event, i), ondblclick: e => e.stopPropagation(),
      onmousedown: e => e.stopPropagation()});
  }

  click(event, i) {
    event.stopPropagation();
    const on = event.target.checked;
    const from = event.shiftKey && this.anchor >= 0 ? Math.min(this.anchor, i) : i;
    const to = event.shiftKey && this.anchor >= 0 ? Math.max(this.anchor, i) : i;
    for (let k = from; k <= to; k++) this.set(k, on);
    this.anchor = i;
    this.changed();
  }

  set(i, on) {
    if (on && this.player.queue[i]) this.checked.set(i, this.player.queue[i]);
    else this.checked.delete(i);
  }

  setAll(on) {
    this.checked.clear();
    if (on) this.player.queue.forEach((song, i) => this.checked.set(i, song));
    this.anchor = -1;
    this.changed();
  }

  clear() { this.setAll(false); }

  /** Après un changement de la file : on garde seulement les rangs qui portent encore le même titre. */
  prune() {
    for (const [i, song] of this.checked) if (this.player.queue[i] !== song) this.checked.delete(i);
  }

  /** Cases et case « tout » à jour, sans redessiner la file. */
  changed() {
    const total = this.player.queue.length;
    this.allBox.checked = total > 0 && this.size === total;
    this.allBox.indeterminate = this.size > 0 && this.size < total;
    this.body.querySelectorAll(".queue-select").forEach(box => { box.checked = this.checked.has(+box.dataset.index); });
    this.onChange();
  }
}
