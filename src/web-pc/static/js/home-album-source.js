"use strict";
/* Réservoir d'une rangée : la lecture parcourt la suite sans modifier les cartes ni leurs curseurs. */
class HomeAlbumSource {
  constructor(read, context = () => ({})) {
    this.read = read;
    this.context = context;
    this.ids = new Set();
    this.next = null;
  }

  append(page) {
    page.albums.forEach(album => this.ids.add(String(album.id)));
    this.next = page.next ?? null;
  }

  async all(isCurrent) {
    const ids = new Set(this.ids), context = this.context(), visited = new Set();
    let next = this.next;
    while (next !== null && isCurrent()) {
      const key = JSON.stringify(next);
      if (visited.has(key)) throw new ApiError(503, "subsonic.unreachable");
      visited.add(key);
      const page = await this.read(next, context);
      if (!isCurrent()) return null;
      page.albums.forEach(album => ids.add(String(album.id)));
      (page.albumKeys || []).forEach(key => context.excluded.add(key));
      (page.artistKeys || []).forEach(key => context.artists.add(key));
      next = page.next ?? null;
    }
    return isCurrent() ? [...ids] : null;
  }

  static recent(collective = false) {
    const path = collective ? "/api/albums/recent" : "/api/home/personal";
    return new HomeAlbumSource(async before => {
      const page = await App.api.get(path, before == null ? undefined : {before});
      return {albums: page.recent, next: page.nextBefore};
    });
  }

  static newest() {
    return new HomeAlbumSource(async page => {
      const data = await App.api.get("/api/albums", {kind: "newest", page});
      return {albums: data.albums, next: data.hasMore ? page + 1 : null};
    });
  }

  static compilations() {
    return new HomeAlbumSource(async id => ({albums: (await App.api.get("/api/artist", {id})).albums, next: null}));
  }

  static selection(context) {
    return new HomeAlbumSource((after, scope) => App.api.post("/api/home/selection", {
      after, excluded: [...scope.excluded], artists: [...scope.artists]}), context);
  }
}
