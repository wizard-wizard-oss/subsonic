"use strict";
/* Un titre par album en lice ; le serveur sélectionne selon la popularité Deezer, les écoutes Subsonic puis le hasard. */
const VotePlayback = (() => {
  async function songs(campaignId, ids, parallel, isCurrent, progress = () => {}) {
    const ordered = Player.shuffled([...new Set(ids)]), result = new Array(ordered.length);
    let next = 0, completed = 0, failed = false;
    const worker = async () => {
      try {
        while (next < ordered.length && isCurrent() && !failed) {
          const index = next++;
          const data = await App.api.get("/api/votes/album-song", {campaign: campaignId, album: ordered[index]});
          result[index] = data.song;
          completed++;
          if (isCurrent()) progress(completed, ordered.length);
        }
      } catch (error) { failed = true; throw error; }
    };
    await Promise.all(Array.from({length: Math.min(parallel, ordered.length)}, worker));
    return isCurrent() ? result.filter(Boolean) : [];
  }

  return {songs};
})();
