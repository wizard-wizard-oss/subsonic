"use strict";
/* Barre du lecteur en bas de page : titre en cours et son cœur, mélange, précédent, lecture, suivant, répétition,
   progression, paroles, file d'attente, haut-parleur et volume. Au survol, une bande de détails apparaît. */

class PlayerBar {
  constructor(root, player) {
    const el = App.el;
    this.player = player;
    this.cover = App.cover("", 48);
    this.title = el("a.player-title", {href: "#/"});
    this.artist = el("div.player-artist");
    this.acousticMix = el("button.link-button.player-acoustic-mix", {type:"button", hidden:true,
      text:App.t("acoustic.same_mood"), title:App.t("acoustic.mix_from_song"),
      onclick:()=>AcousticMix.quick(player.current,this.acousticMix)});
    this.mixOptions = el("button.link-button.player-mix-options",{type:"button",hidden:true,
      title:App.t("acoustic.preset_title"),"aria-label":App.t("acoustic.preset_title"),
      onclick:()=>AcousticMix.choose(player.current,this.mixOptions)},App.icon("more",14));
    this.playButton = el("button.round.play", {onclick: () => player.toggle(), title: App.t("player.play")}, App.icon("play", 20));
    this.loadingStatus = el("span.player-loading-status", {role:"status"});
    this.position = el("span.time", {}, "0:00");
    this.length = el("span.time", {}, "0:00");
    this.bar = el("div.progress-fill");
    this.progress = el("div.progress", {onclick: e => {
      const box = this.progress.getBoundingClientRect();
      player.seekRatio(Math.min(1, Math.max(0, (e.clientX - box.left) / (box.width || 1))));
    }}, this.bar);
    this.volume = el("input.volume", {type: "range", min: 0, max: 1, step: 0.01, value: player.audio.volume,
                                      title: App.t("player.volume"), oninput: e => player.setVolume(+e.target.value)});
    this.heartSlot = el("span.player-favorite-slot");
    this.repeatButton = el("button.round.player-repeat", {type: "button", onclick: () => player.cycleRepeat()});
    this.muteButton = el("button.icon-button.player-mute", {type: "button", onclick: () => player.toggleMute()});
    this.details = el("div.player-details");          // album, année, genre, format : visibles au survol
    this.hoverTimer = null;
    App.append(root, [
      el("div.player-now", {}, this.cover, el("div.player-text", {}, this.title, this.artist,
        el("div.player-mix-actions",{},this.acousticMix,this.mixOptions)), this.heartSlot),
      el("div.player-controls", {},
        el("div.player-buttons", {},
          el("button.round.player-shuffle", {type: "button", onclick: () => player.shuffleUpcoming(),
                                             title: App.t("player.shuffle")}, App.icon("shuffle", 16)),
          el("button.round", {onclick: () => player.previous(), title: App.t("player.previous")}, App.icon("previous", 18)),
          this.playButton,
          el("button.round", {onclick: () => player.next(), title: App.t("player.next")}, App.icon("next", 18)),
          this.repeatButton),
        el("div.player-progress", {}, this.position, this.progress, this.length, this.loadingStatus)),
      el("div.player-extra", {},
        el("button.icon-button.lyrics-toggle", {onclick: () => App.lyrics.toggle(), title: App.t("player.lyrics")}, App.icon("mic", 20)),
        el("button.icon-button.queue-toggle", {onclick: () => App.queuePanel.toggle(), title: App.t("player.queue")},
           App.icon("list", 20)),
        this.muteButton, this.volume),
      this.details,
    ]);
    // survol : la barre s'agrandit (détails du titre) ; si la souris reste, la file d'attente s'ouvre
    root.addEventListener("mouseenter", () => this.hover(true));
    root.addEventListener("mouseleave", () => this.hover(false));
    App.bus.on("queue-panel", open => { if (!open && !root.matches(":hover")) this.expand(false); });
    App.bus.on("player", () => this.refresh());
    App.bus.on("queue", () => this.refreshDetails());
    this.refresh();
  }

  hover(inside) {
    clearTimeout(this.hoverTimer);
    if (inside) {
      App.queuePanel.stay();
      this.hoverTimer = setTimeout(() => {
        this.expand(true);
        this.hoverTimer = setTimeout(() => { if (this.player.queue.length) App.queuePanel.open(); }, 700);
      }, 150);
    } else {
      App.queuePanel.leaveSoon();
      this.hoverTimer = setTimeout(() => { if (!App.queuePanel.isOpen) this.expand(false); }, 300);
    }
  }

  expand(on) {
    if (on) document.body.dataset.player = "open";
    else delete document.body.dataset.player;
  }

  /** « Album · 2017 · Avant-garde · FLAC 1 024 kbps · 3 / 10 » */
  refreshDetails() {
    const player = this.player, song = player.current;
    App.clear(this.details);
    if (!song) return;
    const parts = [song.year, song.genre, QueuePanel.format(song),
                   player.queue.length > 1 ? (player.index + 1) + " / " + player.queue.length : ""].filter(Boolean);
    App.append(this.details, [
      song.albumId ? App.el("a.details-album", {href: "#/album/" + encodeURIComponent(song.albumId), text: song.album || ""})
                   : (song.album ? App.el("span.details-album", {text: song.album}) : null),
      parts.map(part => App.el("span.details-part", {text: String(part)}))]);
  }

  /** Répétition : icône, état et bulle d'aide selon le mode (désactivée, toute la file, le titre seul). */
  refreshRepeat() {
    const mode = this.player.repeat;
    if (this.repeatButton.dataset.mode === mode) return;
    this.repeatButton.dataset.mode = mode;
    this.repeatButton.setAttribute("aria-pressed", String(mode !== "off"));
    this.repeatButton.title = App.t("player.repeat_" + mode);
    App.setIcon(this.repeatButton, mode === "one" ? "repeat_one" : "repeat", 16);
  }

  /** Haut-parleur barré quand le son est coupé ; la réglette suit aussi le raccourci M. */
  refreshVolume() {
    const muted = this.player.muted;
    if (+this.volume.value !== this.player.audio.volume) this.volume.value = this.player.audio.volume;
    if (this.shownMuted === muted) return;
    this.shownMuted = muted;
    this.muteButton.title = App.t(muted ? "player.unmute" : "player.mute");
    this.muteButton.setAttribute("aria-pressed", String(muted));
    App.setIcon(this.muteButton, muted ? "volume_off" : "volume", 18);
  }

  refreshHeart(song) {
    App.clear(this.heartSlot);
    if (song) this.heartSlot.appendChild(SongHeart.button(song, 16)).classList.add("player-favorite");
  }

  refreshLoading() {
    const status = this.player.loadingStatus || "";
    if (this.shownLoading === status) return;
    this.shownLoading = status;
    this.playButton.setAttribute("aria-busy", String(!!status));
    this.loadingStatus.textContent = status ? App.t(status) : "";
    this.playButton.title = status ? App.t(status) + " · " + App.t("player.play") : App.t("player.play");
  }

  refresh() {
    const player = this.player, song = player.current;
    this.acousticMix.hidden = !song || !!song.ext || !App.can("stream") || typeof AcousticMix === "undefined";
    this.mixOptions.hidden = this.acousticMix.hidden;
    this.refreshRepeat();
    this.refreshVolume();
    this.refreshLoading();
    if (this.shownPlaying !== player.playing) {
      this.shownPlaying = player.playing;
      App.setIcon(this.playButton, player.playing ? "pause" : "play", 20);
    }
    this.position.textContent = App.duration(player.position);
    this.length.textContent = App.duration(player.duration);
    const ratio = player.duration ? player.position / player.duration : 0;
    this.bar.style.width = (ratio * 100).toFixed(2) + "%";
    if (!song && this.shown) {
      this.shown = null;
      this.title.textContent = "";
      this.title.href = "#/";
      this.artist.textContent = "";
      const fresh = App.cover("", 48);
      this.cover.replaceWith(fresh);
      this.cover = fresh;
      this.refreshDetails();
      this.refreshHeart(null);
      if (App.music) App.music.updateTitle(0);
    }
    if (song && this.shown !== song) {
      this.shown = song;
      this.title.textContent = song.title;
      this.title.href = song.albumId ? "#/album/" + encodeURIComponent(song.albumId) : "#/";
      this.artist.textContent = song.artist || "";
      const fresh = App.cover(song.coverId, 48);
      this.cover.replaceWith(fresh);
      this.cover = fresh;
      if (App.music) App.music.updateTitle(App.chatPanel ? App.chatPanel.unread : 0);
      this.refreshDetails();
      this.refreshHeart(song);
    }
  }
}
