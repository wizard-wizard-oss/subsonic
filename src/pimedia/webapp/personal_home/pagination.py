"""Validation des positions de lecture et des exclusions opaques de la page."""
from dataclasses import dataclass

from ...shared.limits import is_request_id
from .entities import MAX_SELECTION_KEYS, MAX_SELECTION_SOURCES, SELECTION_KEY_BYTES, SelectionCursor, SourcePosition
from .families import FAMILIES


@dataclass(frozen=True)
class SelectionRequest:
    cursor: SelectionCursor | None
    excluded: tuple
    artists: tuple
    family: str = ''
    refresh: str = ''


def _keys(values):
    if not isinstance(values, list) or len(values) > MAX_SELECTION_KEYS:
        raise ValueError('selection keys')
    for value in values:
        if not isinstance(value, str) or len(value) != SELECTION_KEY_BYTES * 2:
            raise ValueError('selection key')
        if len(bytes.fromhex(value)) != SELECTION_KEY_BYTES:
            raise ValueError('selection key')
    return tuple(value.lower() for value in values)


def _position(data):
    if not isinstance(data, dict) or data.get('kind') not in ('artist', 'genre'):
        raise ValueError('selection source')
    reference = data.get('reference')
    if not isinstance(reference, str) or not 1 <= len(reference) <= 512:
        raise ValueError('selection reference')
    for field in ('offset', 'start'):
        if type(data.get(field)) is not int or not 0 <= data[field] <= 2**31 - 1:
            raise ValueError('selection offset')
    if type(data.get('wrapped')) is not bool:
        raise ValueError('selection wrap')
    return SourcePosition(data['kind'], reference, data['offset'], data['start'], data['wrapped'])


def _cursor(data):
    if not isinstance(data, dict) or data.get('mode') not in ('family', 'related'):
        raise ValueError('selection cursor')
    sources, rotation = data.get('sources'), data.get('rotation')
    if not isinstance(sources, list) or not 1 <= len(sources) <= MAX_SELECTION_SOURCES:
        raise ValueError('selection sources')
    if not isinstance(rotation, str) or len(rotation) > 128:
        raise ValueError('selection rotation')
    positions = tuple(_position(source) for source in sources)
    if data['mode'] == 'family' and any(source.kind != 'genre' for source in positions):
        raise ValueError('selection family')
    return SelectionCursor(data['mode'], positions, rotation)


def selection_request(data):
    if not isinstance(data, dict):
        raise ValueError('selection request')
    excluded, artists = _keys(data.get('excluded', [])), _keys(data.get('artists', []))
    if 'refresh' in data:
        family, refresh = data.get('family'), data['refresh']
        if not isinstance(family, str) or family not in dict(FAMILIES) or not is_request_id(refresh):
            raise ValueError('selection refresh')
        return SelectionRequest(None, excluded, (), family, refresh)
    return SelectionRequest(_cursor(data.get('after')), excluded, artists)
