"""Métadonnées d'album par pages, cache d'une semaine et aucun appel par titre."""
import unittest
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pimedia.storage.database import Database
from pimedia.webapp.schema import MIGRATIONS
from pimedia.webapp.storage.exploration import ExplorationRepository
from urllib.parse import parse_qs,urlsplit
from pimedia.shared.providers.cache import MemoryStore
from pimedia.shared.providers.deezer import Deezer

class AlbumHttp:
    def __init__(self):self.calls=[]
    def get_json(self,url,headers=None):
        self.calls.append(url);path=urlsplit(url).path;params=parse_qs(urlsplit(url).query)
        if path=='/search/album':
            assert params['q']==['Crystalpunk']
            return {'data':[{'id':2,'title':'Crystalpunk','artist':{'name':'Other'}},
                            {'id':1,'title':'Crystalpunk','artist':{'name':'Chalk'}}]}
        if path=='/album/1':
            return {'id':1,'title':'Crystalpunk','artist':{'name':'Chalk'},'tracks':{'data':[
                {'id':10,'title':'Longer','artist':{'name':'Chalk'},'rank':411876}],
                'next':'https://api.deezer.com/album/1/tracks?index=1'}}
        if path=='/album/1/tracks':
            return {'data':[{'id':11,'title':'Pain','artist':{'name':'Chalk'},'rank':385979}]}
        raise AssertionError(path)

class DeezerAlbumTest(unittest.TestCase):
    def test_album_tracks_are_typed_paged_and_reused_for_a_week(self):
        http=AlbumHttp();store=MemoryStore();now=[1000]
        options=dict(store=store,clock=lambda:now[0])
        client=Deezer(http,**options);client.pacer.wait=lambda:None
        tracks=client.album_tracks('Chalk','Crystalpunk')
        self.assertEqual([(t.title,t.rank) for t in tracks],[('Longer',411876),('Pain',385979)])
        self.assertEqual(len(http.calls),3,'recherche, album puis page suivante ; aucun /track')
        now[0]+=6*86400
        again=Deezer(http,**options);again.pacer.wait=lambda:None
        self.assertEqual(again.album_tracks('Chalk','Crystalpunk'),tracks)
        self.assertEqual(len(http.calls),3,'cache partagé et réutilisable après recréation du fournisseur')
        now[0]+=86400+1
        again.album_tracks('Chalk','Crystalpunk')
        self.assertEqual(len(http.calls),6)

    def test_absent_album_search_is_cached_too(self):
        http=AlbumHttp();http.get_json=lambda url,headers=None: http.calls.append(url) or {'data':[]}
        client=Deezer(http,store=MemoryStore());client.pacer.wait=lambda:None
        self.assertEqual(client.album_tracks('Chalk','Missing'),())
        self.assertEqual(client.album_tracks('Chalk','Missing'),())
        self.assertEqual(len(http.calls),1)

    def test_simultaneous_users_share_the_same_requests(self):
        http=AlbumHttp();client=Deezer(http,store=MemoryStore());client.pacer.wait=lambda:None
        with ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(lambda _:client.album_tracks('Chalk','Crystalpunk'),range(8)))
        self.assertTrue(all(result==results[0] for result in results))
        self.assertEqual(len(http.calls),3)

    def test_existing_database_cache_survives_a_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            path=os.path.join(directory,'webapp.db')
            db=Database(path,MIGRATIONS);http=AlbumHttp()
            client=Deezer(http,store=ExplorationRepository(db));client.pacer.wait=lambda:None
            expected=client.album_tracks('Chalk','Crystalpunk');db.close()
            db=Database(path,MIGRATIONS)
            try:
                client=Deezer(http,store=ExplorationRepository(db));client.pacer.wait=lambda:None
                self.assertEqual(client.album_tracks('Chalk','Crystalpunk'),expected)
                self.assertEqual(len(http.calls),3)
            finally:db.close()
