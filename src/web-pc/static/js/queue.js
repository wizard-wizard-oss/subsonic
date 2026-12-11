"use strict";
/* File d'attente : panneau sur toute la largeur, au-dessus du lecteur (comme dans Subsonic). Il s'ouvre quand la
   souris reste sur le lecteur (ou bouton ☰), se ferme quand on clique ailleurs, quand la souris repart au-dessus
   ou avec Échap. Réordonner : glisser la poignée ⋮⋮, ou Alt+↑ / Alt+↓ sur une ligne. Les cases (queue-selection.js)
   permettent de retirer plusieurs titres ou de les ajouter à une playlist ; « Enregistrer » fait de la file une playlist. */

class QueuePanel {
  constructor(player) {
    const el = App.el, t = App.t;
    this.player = player;
    this.isOpen = false;
    this.dragFrom = -1;
    this.leaveTimer = null;
    this.count = el("span.queue-count");
    this.clearButton = App.setIcon(el("button.link-button.queue-clear", {type: "button", onclick: () => player.clearUpcoming()}),
                                   "trash", 14, false, t("player.clear"));
    this.undoButton = App.setIcon(el("button.link-button.queue-undo", {type: "button", onclick: () => player.undo()}),
                                  "undo", 14, false, t("player.undo"));
    this.body = el("tbody");
    this.selection = new QueueSelection(player, this.body, () => this.refreshActions());
    this.saveButton = App.setIcon(el("button.link-button.queue-save", {type: "button", onclick: () => this.save()}),
                                  "save", 14, false, t("player.save"));
    this.removeSelectedButton = el("button.link-button.queue-remove-selected", {type: "button",
      onclick: () => this.removeSelected()});
    this.addSelectedButton = el("button.link-button.queue-add-selected", {type: "button", onclick: () => this.addSelected()});
    const track = App.songColumns.filter(key => key === "track");
    this.metadataColumns = App.songColumns.filter(key => key !== "track");
    const columnHeading = key => el("th.col-" + key, {
      scope: "col", text: SongColumns.label(key), dataset: {songColumn: key}});
    this.table = el("table.queue-table", {},
      el("thead", {}, el("tr", {}, el("th.col-select", {}, this.selection.allBox), el("th.col-grip"), track.map(columnHeading),
        el("th.col-cover"), el("th.col-title", {scope: "col", text: SongColumns.label("title")}),
        this.metadataColumns.map(columnHeading), el("th.col-fav", {"aria-label": App.t("album.favorite")}), el("th.col-tool"))),
      this.body);
    this.root = el("section.queue-drawer", {id: "queue", hidden: true, "aria-label": t("player.queue")},
      el("header.queue-head", {},
        el("h2", {text: t("player.queue")}), this.count,
        el("div.queue-actions", {}, this.removeSelectedButton, this.addSelectedButton, this.clearButton, this.undoButton,
           App.can("playlist") ? this.saveButton : null),
        el("button.icon-button", {type: "button", title: t("settings.close"), onclick: () => this.close()},
           App.icon("close", 16))),
      el("div.queue-scroll", {}, this.table));
    document.body.appendChild(this.root);
    this.refreshActions();
    // la souris repart au-dessus du panneau (ni sur lui, ni sur le lecteur) : on ferme, sans précipitation
    this.root.addEventListener("mouseenter", () => this.stay());
    this.root.addEventListener("mouseleave", () => this.leaveSoon());
    document.addEventListener("mousedown", event => {
      if (this.isOpen && !this.root.contains(event.target) && !this.inPlayer(event.target)) this.close();
    });
    App.bus.on("queue", () => this.render());
    App.bus.on("preferences", () => SongColumns.apply(this.table, "queue"));
    SongColumns.apply(this.table, "queue");
  }

  inPlayer(node) {
    const bar = document.getElementById("player");
    return !!(bar && node && bar.contains(node));
  }

  open() {
    if (this.isOpen) return;
    this.isOpen = true;
    this.root.hidden = false;
    document.body.dataset.queue = "open";
    this.render();
    App.bus.emit("queue-panel", true);
  }

  /** true si le panneau était ouvert (Échap s'arrête là). */
  close() {
    if (!this.isOpen) return false;
    this.stay();
    this.isOpen = false;
    this.root.hidden = true;
    delete document.body.dataset.queue;
    App.bus.emit("queue-panel", false);
    return true;
  }

  toggle() { if (this.isOpen) this.close(); else this.open(); }

  stay() { clearTimeout(this.leaveTimer); }

  /** Appelé aussi par le lecteur quand la souris le quitte ; jamais pendant un glisser-déposer. */
  leaveSoon() {
    this.stay();
    if (!this.isOpen || this.dragFrom >= 0) return;
    this.leaveTimer = setTimeout(() => this.close(), 600);
  }

  render() {
    if (!this.isOpen) return;
    const el = App.el, player = this.player, songs = player.queue;
    const total = songs.reduce((sum, song) => sum + (song.duration || 0), 0);
    this.count.textContent = songs.length ? App.plural("album.tracks", songs.length) + " • " + App.duration(total) : "";
    this.clearButton.disabled = player.index + 1 >= songs.length;
    this.undoButton.disabled = !player.canUndo;
    this.saveButton.disabled = !songs.length;
    this.selection.prune();
    App.clear(this.body);
    if (!songs.length) {
      this.body.appendChild(el("tr.empty", {}, el("td", {text: App.t("player.queue_empty")})));
    } else {
      songs.forEach((song, i) => this.body.appendChild(this.row(song, i)));
    }
    SongColumns.apply(this.table, "queue");
    this.selection.changed();
  }

  /** Actions sur les titres cochés : actives seulement s'il y en a, avec leur nombre. */
  refreshActions() {
    const count = this.selection.size, canAdd = count > 0 && App.can("playlist");
    App.setIcon(this.removeSelectedButton, "close", 14, false, App.t("player.remove_selected", {count}));
    App.setIcon(this.addSelectedButton, "list", 14, false, App.t("player.add_selected", {count}));
    this.removeSelectedButton.disabled = !count;
    this.removeSelectedButton.hidden = this.addSelectedButton.hidden = !count;
    this.addSelectedButton.disabled = !canAdd;
  }

  removeSelected() {
    const indexes = this.selection.indexes();
    this.selection.clear();
    this.player.removeIndexes(indexes);
  }

  addSelected() {
    const songs = this.selection.songs();
    if (songs.length) App.playlists.pick(App.playlists.payloadOf(songs, songs.length === 1 ? songs[0].title : ""));
  }

  /** « Enregistrer » : une nouvelle playlist avec toute la file, dans l'ordre. */
  async save() {
    const songs = this.player.queue.slice();
    if (!songs.length) return;
    const label = App.t("player.saved_name", {date: new Date().toLocaleDateString("fr-FR")});
    const created = await App.playlists.create(App.playlists.payloadOf(songs, label));
    if (created) App.bus.emit("playlist-changed", created.id);
  }

  row(song, i) {
    const el = App.el, player = this.player, current = i === player.index;
    const row = el("tr.queue-row" + (current ? ".current" : ""), {
      draggable: "true", tabIndex: 0, dataset: {index: i},
      ondblclick: () => player.playAt(i),
      onkeydown: e => this.onKey(e, i),
      ondragstart: e => this.dragStart(e, i, row), ondragover: e => this.dragOver(e, row),
      ondragleave: () => row.classList.remove("drop-before", "drop-after"),
      ondrop: e => this.drop(e, i, row), ondragend: () => this.dragEnd()},
      el("td.col-select", {}, this.selection.checkbox(i)),
      el("td.col-grip", {title: App.t("player.drag"), text: "⋮⋮"}),
      SongColumns.cell(song, "track", "td.col-track"),
      el("td.col-cover", {}, App.cover(song.coverId || song.imageUrl, 32)),
      el("td.col-title", {}, current ? App.icon(player.playing ? "volume" : "play", 14) : null,
        el("span", {text: song.title})),
      this.metadataColumns.map(key => SongColumns.cell(song, key, "td.col-" + key)),
      el("td.col-fav", {}, SongHeart.button(song, 16)),
      el("td.col-tool", {}, current ? null : App.setIcon(el("button.link-button", {type: "button",
        title: App.t("player.remove"), onclick: e => { e.stopPropagation(); player.removeAt(i); }}), "close", 14)));
    return row;
  }

  /** Résumé du lecteur : format et débit, ou nom de la source externe. */
  static format(song) {
    if (song.ext) return App.t("ext.sources." + song.ext);
    return [song.suffix ? SongColumns.format(song, "format") : "",
            song.bitRate ? SongColumns.format(song, "bitrate") : ""].filter(Boolean).join(" ");
  }

  onKey(event, i) {
    const player = this.player;
    if (event.altKey && (event.key === "ArrowUp" || event.key === "ArrowDown")) {
      event.preventDefault();
      event.stopPropagation();
      const to = i + (event.key === "ArrowUp" ? -1 : 1);
      player.move(i, to);
      const moved = this.body.querySelector('tr[data-index="' + Math.max(0, Math.min(to, player.queue.length - 1)) + '"]');
      if (moved) moved.focus();
    } else if (event.key === "Enter") {
      player.playAt(i);
    } else if (event.key === "Delete" || event.key === "Backspace") {
      player.removeAt(i);
    }
  }

  // --- glisser-déposer ---
  dragStart(event, i, row) {
    this.dragFrom = i;
    this.stay();
    row.classList.add("dragging");
    if (event.dataTransfer) {
      event.dataTransfer.effectAllowed = "move";
      event.dataTransfer.setData("text/plain", String(i));
    }
  }

  dragOver(event, row) {
    if (this.dragFrom < 0) return;
    event.preventDefault();
    const after = QueuePanel.isAfter(event, row);
    row.classList.toggle("drop-after", after);
    row.classList.toggle("drop-before", !after);
  }

  drop(event, i, row) {
    if (this.dragFrom < 0) return;
    event.preventDefault();
    let to = QueuePanel.isAfter(event, row) ? i + 1 : i;
    if (this.dragFrom < to) to--;                              // la ligne déplacée libère sa place
    const from = this.dragFrom;
    this.dragEnd();
    this.player.move(from, to);
  }

  dragEnd() {
    this.dragFrom = -1;
    this.body.querySelectorAll(".dragging, .drop-before, .drop-after")
      .forEach(row => row.classList.remove("dragging", "drop-before", "drop-after"));
  }

  /** Dépôt sous la ligne visée si la souris est dans sa moitié basse. */
  static isAfter(event, row) {
    const box = row.getBoundingClientRect();
    return event.clientY > box.top + box.height / 2;
  }
}
