"use strict";
/* Adresse du portrait conservée sans expiration, par compte et identifiant local d'artiste. */
const ArtistImages = {
  pending: new Map(),

  key(id) {
    return App.user ? "artist-image." + JSON.stringify([App.user.id, String(id)]) : null;
  },

  get(id, refresh = false) {
    const owner = App.user && App.user.id, key = this.key(id);
    if (!key) return App.api.get("/api/artist/image", {id});
    if (refresh) this.forget(id);
    const cached = App.local.get(key, null);
    if (cached && typeof cached.imageUrl === "string" && cached.imageUrl) return Promise.resolve(cached);
    if (this.pending.has(key)) return this.pending.get(key);
    const request = App.api.get("/api/artist/image", {id}).then(data => {
      if (App.user && App.user.id === owner && this.pending.get(key) === request && data.imageUrl) {
        App.local.set(key, data);
      }
      return data;
    }).finally(() => {
      if (this.pending.get(key) === request) this.pending.delete(key);
    });
    this.pending.set(key, request);
    return request;
  },

  forget(id, imageUrl) {
    const key = this.key(id);
    if (!key) return;
    const cached = App.local.get(key, null);
    if (imageUrl && (!cached || cached.imageUrl !== imageUrl)) return;
    App.local.remove(key);
    this.pending.delete(key);
  },
};
