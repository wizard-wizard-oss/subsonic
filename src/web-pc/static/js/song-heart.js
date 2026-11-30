"use strict";
/* Cœur d'un titre : favori Subsonic (song.starred), ou favori d'ailleurs pour YouTube, SoundCloud et Jamendo
   (ExtMusic.favorites). Le même titre peut être affiché à plusieurs endroits (lecteur, file, page d'album) : tous
   ses cœurs changent ensemble. */

const SongHeart = {
  key(song) { return (song.ext ? "ext:" : "song:") + song.id; },

  isOn(song) { return song.ext ? ExtMusic.favorites.has(song.id) : !!song.starred; },

  button(song, size = 16) {
    const button = App.el("button.heart" + (size > 20 ? ".big" : ""), {type: "button",
      title: App.t(song.ext ? "ext.favorite" : "album.favorite"), dataset: {favoriteKey: this.key(song)},
      onclick: event => { event.stopPropagation(); this.toggle(song); }, ondblclick: event => event.stopPropagation()});
    return this.paint(button, this.isOn(song));
  },

  paint(button, on) {
    button.classList.toggle("on", on);
    button.setAttribute("aria-pressed", String(on));
    return App.setIcon(button, "heart", button.classList.contains("big") ? 24 : 16, on);
  },

  async toggle(song) {
    const on = !this.isOn(song);
    try {
      if (song.ext) await App.api.post("/api/ext/favorite", {item: song, on});
      else await App.api.post("/api/favorite", {kind: "song", id: song.id, on});
    } catch (error) {
      App.toast(App.errorText(error), "error");
      return;
    }
    this.remember(song, on);
    this.refresh(song);
  },

  /** Le même titre Subsonic peut être plusieurs fois dans la file : chaque exemplaire garde le bon état. */
  remember(song, on) {
    if (song.ext) {
      if (on) ExtMusic.favorites.add(song.id); else ExtMusic.favorites.delete(song.id);
      return;
    }
    song.starred = on;
    const queue = App.player ? App.player.queue : [];
    queue.forEach(other => { if (!other.ext && other.id === song.id) other.starred = on; });
  },

  refresh(song) {
    const key = this.key(song), on = this.isOn(song);
    document.querySelectorAll("button.heart[data-favorite-key]").forEach(button => {
      if (button.dataset.favoriteKey === key) this.paint(button, on);
    });
  },
};
