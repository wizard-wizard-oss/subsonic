"""Quatre sélections personnelles : vrais signaux, familles distinctes et variété."""
import unittest
from types import SimpleNamespace

from pimedia.webapp.personal_home.entities import Album, AlbumPage, Seed, TasteSignal
from pimedia.webapp.personal_home.families import family_of
from pimedia.webapp.personal_home.selections import HomeSelections


def seed(identity, genre, artist=None):
    return Seed(identity, 'Song', 'artist-' + identity, artist or identity, 'album-' + identity,
                'Album ' + identity, genre, 'cover')


class HomeSelectionsTest(unittest.TestCase):
    def setUp(self):
        self.signals = []
        self.calls = []
        self.catalog = SimpleNamespace(related=self.related, family_albums=self.family_albums)
        self.sources = SimpleNamespace(signals=lambda user: tuple(self.signals))
        self.selections = HomeSelections(self.catalog, self.sources)

    def related(self, user, source, excluded, rotation=""):
        self.calls.append(('related', source.id))
        return AlbumPage((Album('related-' + source.id, 'Related', 'Band ' + source.id),))

    def family_albums(self, user, family, excluded, rotation=""):
        self.calls.append(('family', family))
        return AlbumPage((Album('family-' + family, 'Style album', 'Style band ' + family),))

    def test_two_recent_albums_from_different_broad_families_then_two_favorite_styles(self):
        self.signals = [TasteSignal(seed('mgla', 'Black Metal'), 'history', 2),
                        TasteSignal(seed('doom', 'Funeral Doom Metal'), 'history', 1),
                        TasteSignal(seed('rap', 'Hip-Hop'), 'history', 5)]
        result = self.selections.build(None)
        self.assertEqual([row.kind for row in result.rows], ['history', 'history', 'style', 'style'])
        self.assertEqual([row.seed.id for row in result.rows[:2]], ['mgla', 'rap'])
        self.assertEqual([row.family for row in result.rows[2:]], ['hiphop', 'metal'])
        self.assertEqual(result.seed.id, 'mgla')

    def test_favorites_and_uploads_are_used_without_inventing_listens(self):
        self.signals = [TasteSignal(seed('guru', 'Hip Hop'), 'favorites'),
                        TasteSignal(seed('soul', 'Alternative R&B'), 'uploads')]
        result = self.selections.build(None)
        self.assertEqual(result.basis, 'favorites')
        self.assertEqual([row.kind for row in result.rows[:2]], ['favorites', 'uploads'])
        self.assertEqual([row.family for row in result.rows[2:]], ['hiphop', 'soul'])

    def test_listens_outrank_many_uploaded_albums_and_album_favorites_do_not_count_twice(self):
        listened = seed('jazz', 'Acid Jazz')
        favorite = seed('guru', 'Rap Français')
        self.signals = [TasteSignal(listened, 'history', 3), TasteSignal(favorite, 'favorites'),
                        TasteSignal(favorite, 'favorites')]
        self.signals += [TasteSignal(seed(str(i), 'Black Metal'), 'uploads') for i in range(20)]
        self.assertEqual([row.family for row in self.selections.build(None).rows if row.kind == 'style'],
                         ['jazz', 'hiphop'])

    def test_no_second_because_row_from_another_metal_subgenre_or_missing_genre(self):
        self.signals = [TasteSignal(seed('black', 'Black Metal'), 'history'),
                        TasteSignal(seed('doom', 'Doom Metal'), 'history'),
                        TasteSignal(seed('unknown', ''), 'history')]
        result = self.selections.build(None)
        self.assertEqual([row.kind for row in result.rows], ['history', 'style'])

    def compilation(self, order):
        """Titres d'une compilation : artistes différents, style présent sur une partie seulement."""
        tracks = [('t1', 'Betty Willis', ''), ('t2', 'Meg Myles', 'Soul and R&B'), ('t3', 'Jo Armstead', ''),
                  ('t4', 'Ann Cole', 'Soul and R&B')]
        return [TasteSignal(Seed(tracks[i][0], 'Song', '', tracks[i][1], 'comp', 'Northern Girls', tracks[i][2], ''),
                            'history') for i in order]

    def test_a_compilation_listened_track_by_track_gives_one_stable_album_start(self):
        self.catalog.album = lambda user, identity: Album(identity, 'Northern Girls', 'Various', 'various')
        older = TasteSignal(seed('vaniel', 'Coldwave/Post-Punk', 'Ventre De Biche'), 'history')
        plans = [self.selections.build(None) for self.signals in
                 (self.compilation([0, 1, 2, 3]) + [older], self.compilation([2, 0, 3, 1]) + [older])]
        for plan in plans:
            first = plan.rows[0].seed
            self.assertEqual((first.album_id, first.genre, first.artist, first.artist_id),
                             ('comp', 'Soul and R&B', 'Various', ''))
            self.assertEqual(plan.rows[1].seed.album_id, 'album-vaniel')
        self.assertEqual(plans[0].rows, plans[1].rows, "l'ordre des titres écoutés ne change plus les rangées")

    def test_a_start_without_any_album_is_replaced_by_the_next_listened_album(self):
        self.signals = [TasteSignal(seed('empty', 'Soul'), 'history'), TasteSignal(seed('rap', 'Hip Hop'), 'history'),
                        TasteSignal(seed('black', 'Black Metal'), 'history')]
        related = self.related
        self.catalog.related = lambda user, source, excluded, rotation="": (
            AlbumPage() if source.id == 'empty' else related(user, source, excluded, rotation))
        rows = [row for row in self.selections.build(None).rows if row.kind == 'history']
        self.assertEqual([row.seed.id for row in rows], ['rap', 'black'])

    def test_a_start_without_a_known_style_does_not_block_a_second_one(self):
        self.signals = [TasteSignal(seed('unknown', ''), 'history'), TasteSignal(seed('rap', 'Hip Hop'), 'history')]
        rows = [row for row in self.selections.build(None).rows if row.kind == 'history']
        self.assertEqual([row.seed.id for row in rows], ['unknown', 'rap'])

    def test_no_evidence_produces_no_personal_selection(self):
        result = self.selections.build(None)
        self.assertEqual((result.basis, result.seed, result.rows), ('newest', None, ()))
        self.assertEqual(self.calls, [])

    def test_all_rows_receive_preceding_albums_and_seed_albums_as_exclusions(self):
        self.signals = [TasteSignal(seed('black', 'Black Metal'), 'history'),
                        TasteSignal(seed('rap', 'Hip Hop'), 'history')]
        exclusions = []
        def related(user, source, excluded, rotation=""):
            exclusions.append({album.id for album in excluded})
            return self.related(user, source, excluded)
        self.catalog.related = related
        self.selections.build(None)
        self.assertIn('album-black', exclusions[0])
        self.assertIn('album-rap', exclusions[0])
        self.assertIn('related-black', exclusions[1])

    def test_family_names_cover_variants_without_confusing_rap_and_rock(self):
        for genre, expected in [('Black / Death Metal', 'metal'), ('Funeral Doom', 'metal'),
                                ('Hip-Hop/Rap', 'hiphop'), ('Rap Français', 'hiphop'),
                                ('Alternative R&B', 'soul'), ('Funk / Soul', 'soul'),
                                ('Jazz+Funk', 'jazz'), ('Stoner Rock', 'rock'),
                                ('Trap', 'hiphop'), ('Electronic', 'electronic'),
                                ('triphop', 'electronic'), ('progressivetechno', 'electronic'),
                                ('melodichouse', 'electronic'), ('drumandbass', 'electronic'),
                                ('boombap','hiphop'), ('neosoul','soul'), ('bossanova','world'),
                                ('Inconnu', ''), ('', '')]:
            with self.subTest(genre=genre):
                self.assertEqual(family_of(genre), expected)

    def test_hiphop_favorites_and_uploads_are_enough_without_a_single_listen(self):
        genres = ['Hip Hop'] * 28 + ['Hip-Hop'] * 15 + ['Rap'] * 4 + ['R&B'] * 3 + ['Funk / Soul'] * 3
        self.signals = [TasteSignal(seed(str(index), genre), 'favorites') for index, genre in enumerate(genres)]
        self.signals += [TasteSignal(seed('upload-%s' % i, 'Hip-Hop'), 'uploads') for i in range(4)]
        result = self.selections.build(None)
        self.assertEqual([row.kind for row in result.rows], ['favorites', 'favorites', 'style', 'style'])
        self.assertEqual([row.family for row in result.rows[2:]], ['hiphop', 'soul'])


class CachedHomeSelectionsTest(unittest.TestCase):
    """Le plan des rangées est gardé par compte : la réouverture de l'accueil ne relit pas le catalogue."""
    related, family_albums = HomeSelectionsTest.related, HomeSelectionsTest.family_albums

    def setUp(self):
        HomeSelectionsTest.setUp(self)
        from pimedia.webapp.library.cache import RefreshingCache
        self.tasks = []
        self.user = SimpleNamespace(id=1)
        self.selections = HomeSelections(self.catalog, self.sources, clock=lambda: 0,
                                         cache=RefreshingCache(600, 86400, clock=lambda: 0, background=self.tasks.append))
        self.signals = [TasteSignal(seed('rap', 'Hip-Hop'), 'history', 5)]

    def test_plan_is_reused_without_reading_the_catalog_again(self):
        first = self.selections.build(self.user)
        self.calls.clear()
        self.assertEqual(self.selections.build(self.user), first)
        self.assertEqual((self.calls, self.tasks), ([], []))

    def test_new_signals_serve_the_last_plan_then_rebuild_it_in_background(self):
        self.selections.build(self.user)
        self.signals = [TasteSignal(seed('mgla', 'Black Metal'), 'history', 5)]
        self.assertEqual(self.selections.build(self.user).seed.id, 'rap')
        self.assertEqual(len(self.tasks), 1)
        self.tasks.pop()()
        self.assertEqual(self.selections.build(self.user).seed.id, 'mgla')

    def test_forgotten_plan_is_rebuilt_before_answering(self):
        self.selections.build(self.user)
        self.signals = [TasteSignal(seed('mgla', 'Black Metal'), 'history', 5)]
        self.selections.forget(self.user)
        self.assertEqual(self.selections.build(self.user).seed.id, 'mgla')

    def test_refresh_after_a_listen_rebuilds_the_plan_before_the_next_visit(self):
        self.selections.build(self.user)
        self.signals = [TasteSignal(seed('mgla', 'Black Metal'), 'history', 5)]
        self.selections.refresh(self.user)
        self.assertEqual(len(self.tasks), 1)
        self.tasks.pop()()
        self.assertEqual(self.selections.build(self.user).seed.id, 'mgla')
        self.assertEqual(self.tasks, [], "le plan déjà reconstruit est servi sans nouveau calcul")

    def test_plan_built_while_subsonic_failed_is_served_once_then_rebuilt(self):
        broken = [True]
        related = self.related

        def flaky(user, source, excluded, rotation=""):
            return AlbumPage(complete=False) if broken[0] else related(user, source, excluded, rotation)
        self.catalog.related = flaky
        self.assertEqual([row.kind for row in self.selections.build(self.user).rows], ['style'])
        broken[0] = False
        self.assertEqual([row.kind for row in self.selections.build(self.user).rows], ['style'])
        self.assertEqual(len(self.tasks), 1, "un plan incomplet est refait dès la visite suivante")
        self.tasks.pop()()
        self.assertEqual([row.kind for row in self.selections.build(self.user).rows], ['history', 'style'])
        self.assertEqual(self.tasks, [])
