"""Données du dictionnaire de Codemori, réparties par thème (voir ../dictionnaire.py)."""
ENTRIES = []


def E(term, fr, cat, definition, ex=None, see=(), full=None, origin='en'):
    """Ajoute une entrée. `fr` = traduction française (None si le terme est déjà français)."""
    e = {'term': term}
    if full:
        e['full'] = full
    e['origin'] = origin
    if fr and origin != 'fr':
        e['fr'] = fr
    e['category'] = cat
    e['definition'] = definition
    if ex:
        e['example'] = ex
    if see:
        e['see'] = list(see)
    ENTRIES.append(e)


def S(cat, rows):
    """Entrées compactes : (terme, traduction | '' si inutile | None si terme français, définition[, forme longue])."""
    for r in rows:
        term, fr, d = r[0], r[1], r[2]
        full = r[3] if len(r) > 3 else None
        E(term, fr or None, cat, d, full=full, origin='fr' if fr is None else 'en')
