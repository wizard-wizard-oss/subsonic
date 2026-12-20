"""Lance tous les parcours navigateur (jsdom) : chaque parcours a son propre serveur de test, tout neuf.
Usage : python3 -m tests.run_e2e [chemin vers jsdom]   (sinon JSDOM_PATH, sinon « jsdom » trouvé par Node)
Code de sortie : 0 si tout est OK, 1 sinon."""
import os
import subprocess
import sys

from tests.support import ROOT

PI_HARNESS = "tests.e2e_harness"
PC_HARNESS = "tests.e2e_webapp_harness"
JOURNEYS = [   # (parcours, serveur de test)
    ("e2e_podcasts.js", PI_HARNESS),
    ("e2e_music.js", PI_HARNESS),
    ("e2e_queue.js", PI_HARNESS),
    ("e2e_hifi.js", PI_HARNESS),
    ("e2e_webapp.js", PC_HARNESS),
    ("e2e_help.js", PC_HARNESS),
    ("e2e_mobile_page.js", PC_HARNESS),
    ("e2e_desktop_page.js", PC_HARNESS),
    ("e2e_home_suggestions.js", "tests.e2e_home_suggestions_harness"),
    ("e2e_webapp_queue.js", PC_HARNESS),
    ("e2e_listen_later.js", PC_HARNESS),
    ("e2e_notifications.js", PC_HARNESS),
    ("e2e_album_tags.js", PC_HARNESS),
    ("e2e_votes.js", PC_HARNESS),
]
TIMEOUT = 300


def run_journey(script, harness, jsdom):
    server = subprocess.Popen([sys.executable, "-m", harness, str(TIMEOUT)], cwd=ROOT,
                              stdout=subprocess.PIPE, text=True)
    try:
        port = server.stdout.readline().strip()
        if not port.isdigit():
            print("FAIL %s : le serveur de test n'a pas démarré" % script)
            return False
        result = subprocess.run(["node", os.path.join("tests", script), port, jsdom], cwd=ROOT,
                                timeout=TIMEOUT)
        return result.returncode == 0
    finally:
        server.kill()
        server.wait()


def main():
    jsdom = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("JSDOM_PATH", "jsdom")
    failed = []
    for script in ("e2e_mobile.js", "e2e_weekly_releases.js", "e2e_weekly_radar.js", "e2e_weekly_filters.js", "e2e_personal_home.js",
                   "e2e_news_cards.js", "e2e_playlist_focus.js", "e2e_mix_playlist.js", "e2e_desktop_home.js", "e2e_desktop_navigation.js", "e2e_desktop_breakpoint.js",
                   "e2e_library_shortcuts.js", "e2e_song_actions.js", "e2e_artist_images.js", "e2e_artist_similarities.js", "e2e_favorites.js", "e2e_playlist_gallery.js",
                   "e2e_acoustic.js", "e2e_acoustic_mix.js", "e2e_acoustic_auto.js", "e2e_acoustic_worker.js", "e2e_acoustic_contributor.js", "e2e_player_controls.js", "e2e_lyrics.js", "e2e_votes_playback.js", "e2e_vote_album_selection.js", "e2e_votes_top.js", "e2e_votes_results.js", "e2e_home_sections.js", "e2e_home_album_source.js"):
        result = subprocess.run(["node", os.path.join("tests", script), jsdom], cwd=ROOT, timeout=TIMEOUT)
        if result.returncode:
            failed.append(script)
    for script, harness in JOURNEYS:
        print("== " + script, flush=True)
        if not run_journey(script, harness, jsdom):
            failed.append(script)
    print("Parcours en échec : " + ", ".join(failed) if failed else "Tous les parcours sont OK")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
