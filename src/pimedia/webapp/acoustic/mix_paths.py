"""Chemins bornés de morceaux, avec identité et diversité des artistes."""
from dataclasses import dataclass
from functools import cached_property


@dataclass(frozen=True)
class MixPath:
    items: tuple
    artists: frozenset
    songs: frozenset
    cost: float = 0.
    crossed: bool = False

    @classmethod
    def start(cls, seed):
        return cls((seed,),frozenset((seed.track.artist,)) if seed.track.artist else frozenset(),
                   frozenset((seed.track.song,)))

    @property
    def last(self):
        return self.items[-1]

    @cached_property
    def seconds(self):
        return sum(item.track.duration for item in self.items)

    def accepts(self,item):
        return item.track.song not in self.songs and (
            not item.track.artist or item.track.artist not in self.artists)

    def extend(self,item,cost,crossed=False):
        return MixPath((*self.items,item),self.artists | ({item.track.artist} if item.track.artist else set()),
                       self.songs | {item.track.song},self.cost+cost,self.crossed or crossed)

    @cached_property
    def rank(self):
        # Plus de titres compatibles d'abord, puis le coût cumulé de leurs transitions.
        return (-len(self.items),self.cost,tuple(item.track.song for item in self.items))
