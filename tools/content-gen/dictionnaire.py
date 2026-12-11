"""Construit content/dictionnaire.yaml à partir des données de tools/content-gen/dico/.

- supprime les doublons (même terme, sans tenir compte de la casse) ;
- vérifie les renvois « voir aussi » (les renvois cassés sont retirés et signalés) ;
- calcule la lettre et les pistes (langages) concernées par chaque terme ;
- trie dans l'ordre alphabétique des dictionnaires (sans accents ni casse).

Usage : python3 dictionnaire.py ../../content/dictionnaire.yaml
"""
import re
import sys
import unicodedata

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import yaml  # noqa: E402

from dico import ENTRIES  # noqa: E402
from dico import prog, poo_langages, algo_donnees, web_reseau, systeme, hardware, graphique, genie, securite, donnees_cloud, ia_maths, technos, jargon  # noqa: E402,F401

CATEGORIES = {
    'prog': 'Programmation', 'poo': 'Objets et conception', 'langages': 'Langages et outils de langage', 'algo': 'Algorithmes et structures',
    'donnees': 'Données et bases de données', 'web': 'Web', 'reseau': 'Réseau', 'systeme': 'Systèmes', 'hardware': 'Matériel',
    'graphique': 'Graphismes 3D', 'securite': 'Cybersécurité', 'cloud': 'Cloud et systèmes distribués', 'outils': 'Outils et DevOps',
    'genie': 'Génie logiciel', 'methodes': 'Méthodes de travail', 'ia': 'Intelligence artificielle', 'maths': 'Mathématiques', 'jargon': 'Vocabulaire courant',
}
GENERAL_CODE = {'prog', 'poo', 'algo', 'outils', 'genie'}
CAT_TRACKS = {
    'web': {'web', 'php'}, 'reseau': {'reseau'}, 'systeme': {'reseau', 'hardware'}, 'hardware': {'hardware'},
    'graphique': {'opengl', 'vulkan'}, 'securite': {'reseau', 'web', 'php'}, 'donnees': {'php', 'python', 'web'},
    'cloud': {'reseau'}, 'ia': {'python'},
}
CODE_TRACKS = {'rust', 'cpp', 'java', 'python', 'php'}
KEYWORDS = [
    (r'\bRust\b|Cargo|borrow|`fn |`let |crates\.io|#\[', 'rust'),
    (r'C\+\+|\bSTL\b|`std::|#include|g\+\+|\bCMake\b', 'cpp'),
    (r'\bJava\b(?!Script)|\bJVM\b|\bJDK\b|javac|Spring|Maven|Gradle|Kotlin', 'java'),
    (r'\bPython\b|\bpip\b|PEP 8|Django|Flask|FastAPI|PyTorch|scikit', 'python'),
    (r'\bPHP\b|Laravel|Symfony|Composer|Twig|\$_', 'php'),
    (r'\bHTML\b|\bCSS\b|JavaScript|TypeScript|navigateur|\bDOM\b|React|frontend', 'web'),
    (r'OpenGL|GLSL|\bVBO\b|\bVAO\b', 'opengl'),
    (r'Vulkan|SPIR-V|swapchain', 'vulkan'),
]


def norm(s):
    s = unicodedata.normalize('NFD', s.lower())
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn')


def sort_key(e):
    # Ordre des dictionnaires : lettre à lettre, sans tenir compte des espaces, tirets ni ponctuation
    k = re.sub(r'[^a-z0-9]', '', norm(e['term'].replace('œ', 'oe')))
    return (k, e['term'].lower(), e['term'])


def letter(e):
    k = sort_key(e)[0]
    return k[0].upper() if k and k[0].isalpha() else '#'


def main(out):
    seen, entries, dupes = {}, [], []
    for e in ENTRIES:
        n = norm(e['term'])
        if n in seen:
            dupes.append(e['term'])
            continue
        seen[n] = e
        entries.append(e)
    by_norm = {norm(e['term']): e['term'] for e in entries}
    broken = []
    for e in entries:
        if e['category'] not in CATEGORIES:
            raise SystemExit(f"Catégorie inconnue « {e['category']} » pour {e['term']}")
        ok = []
        for s in e.get('see', []):
            t = by_norm.get(norm(s))
            if t and t != e['term']:
                ok.append(t)
            else:
                broken.append(f"{e['term']} → {s}")
        if ok:
            e['see'] = ok
        else:
            e.pop('see', None)
        text = ' '.join([e['term'], e.get('full', ''), e['definition'], e.get('example', '')])
        tracks = set(CAT_TRACKS.get(e['category'], set()))
        if e['category'] in GENERAL_CODE:
            tracks |= CODE_TRACKS
        for pattern, track in KEYWORDS:
            if re.search(pattern, text):
                tracks.add(track)
        if tracks:
            e['tracks'] = sorted(tracks)
        e['letter'] = letter(e)
    entries.sort(key=sort_key)
    data = {'categories': CATEGORIES, 'entries': entries}
    with open(out, 'w') as f:
        f.write("# Dictionnaire de Codemori — généré par tools/content-gen/dictionnaire.py (ne pas modifier à la main)\n")
        yaml.dump(data, f, Dumper=yaml.SafeDumper, allow_unicode=True, sort_keys=False, width=1000)
    print(f'{len(entries)} termes écrits dans {out}')
    if dupes:
        print(f'{len(dupes)} doublon(s) ignoré(s) : ' + ', '.join(dupes))
    if broken:
        print(f'{len(broken)} renvoi(s) retiré(s) : ' + ' ; '.join(broken))


if __name__ == '__main__':
    main(sys.argv[1])
