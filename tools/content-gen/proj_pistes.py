"""Projets dédiés aux pistes Python, PHP, HTML/CSS, Hardware, OpenGL, Vulkan et Réseau.

Les sorties attendues des tests sont calculées en exécutant la solution de référence
(Python, ou PHP pour les projets PHP) : l'énoncé et les tests ne peuvent pas diverger.
Les autres langages (C++) sont ensuite vérifiés par le runner (verify-content).

Usage : python3 proj_pistes.py ../../content/projects/6-pistes.yaml
"""
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from projgen import code, dump  # noqa: E402

PY_START = code('''
    import sys

    for ligne in sys.stdin.read().splitlines():
        # À toi de jouer !
        pass
''')
PHP_START = code('''
    <?php
    $lignes = file('php://stdin', FILE_IGNORE_NEW_LINES);
    foreach ($lignes as $ligne) {
        // À toi de jouer !
    }
''')
CPP_START = code('''
    #include <iostream>
    #include <string>
    using namespace std;

    int main() {
        string ligne;
        while (getline(cin, ligne)) {
            // À toi de jouer !
        }
    }
''')
STARTS = {'python': PY_START, 'php': PHP_START, 'cpp': CPP_START}


def run_ref(lang, src, inp):
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, 'main.py' if lang == 'python' else 'main.php')
        open(f, 'w').write(src)
        cmd = ['python3', '-I', f] if lang == 'python' else ['php', f]
        r = subprocess.run(cmd, input=inp, capture_output=True, text=True, timeout=10)
        if r.returncode != 0:
            raise SystemExit(f'Solution de référence en échec ({lang}) :\n{r.stderr}\nEntrée :\n{inp}')
        return r.stdout.rstrip('\n')


def step(id, title, prompt, sols, inputs=(), hidden=(), hints=(), xp=40, checks=None, starters=None):
    sols = {k: code(v) for k, v in sols.items()}
    d = {'id': id, 'title': title, 'prompt': code(prompt).strip('\n'), 'hints': list(hints),
         'starters': starters or {k: STARTS[k] for k in sols}, 'solutions': sols}
    if checks is not None:
        d['checks'] = checks
    else:
        ref = 'python' if 'python' in sols else 'php'
        tests = []
        for inp, hid in [(i, False) for i in inputs] + [(i, True) for i in hidden]:
            inp = code(inp)
            t = {'input': inp, 'output': run_ref(ref, sols[ref], inp)}
            if hid:
                t['hidden'] = True
            tests.append(t)
        d['tests'] = tests
    d['xp'] = xp
    return d


def project(slug, level, title, summary, description, objectives, constraints, languages, steps, track=None):
    p = {'slug': slug, 'level': level, 'title': title, 'summary': summary,
         'description': code(description).strip('\n'), 'objectives': objectives,
         'constraints': constraints, 'languages': languages}
    if track:
        p['track'] = track
    p['steps'] = steps
    return p


P = []

# ====================================================================== PYTHON
LOGS_1 = '''
    import sys

    NIVEAUX = ['ERROR', 'WARN', 'INFO', 'DEBUG']

    compte = {n: 0 for n in NIVEAUX}
    ignorees = 0
    for ligne in sys.stdin.read().splitlines():
        if not ligne.strip():
            continue
        morceaux = ligne.split(maxsplit=4)
        if len(morceaux) < 4 or morceaux[2] not in compte:
            ignorees += 1
            continue
        compte[morceaux[2]] += 1

    for n in NIVEAUX:
        print(f"{n} : {compte[n]}")
    print(f"Lignes ignorées : {ignorees}")
'''
LOGS_2 = '''
    import sys
    from collections import Counter

    NIVEAUX = ['ERROR', 'WARN', 'INFO', 'DEBUG']

    compte = {n: 0 for n in NIVEAUX}
    services = Counter()
    premiere_erreur = None
    ignorees = 0
    for ligne in sys.stdin.read().splitlines():
        if not ligne.strip():
            continue
        morceaux = ligne.split(maxsplit=4)
        if len(morceaux) < 4 or morceaux[2] not in compte:
            ignorees += 1
            continue
        _, heure, niveau, service = morceaux[:4]
        message = morceaux[4] if len(morceaux) == 5 else ''
        compte[niveau] += 1
        services[service] += 1
        if niveau == 'ERROR' and premiere_erreur is None:
            premiere_erreur = f"{heure} {service} {message}".rstrip()

    for n in NIVEAUX:
        print(f"{n} : {compte[n]}")
    print(f"Lignes ignorées : {ignorees}")
    print(f"Première erreur : {premiere_erreur or 'aucune'}")
    print("Top services :")
    classement = sorted(services.items(), key=lambda kv: (-kv[1], kv[0]))
    for rang, (nom, n) in enumerate(classement[:3], start=1):
        print(f"{rang}. {nom} ({n})")
'''
LOG_IN = '''
    2026-12-07 10:15:02 INFO api Démarrage du serveur
    2026-12-07 10:15:03 DEBUG db Connexion ouverte
    2026-12-07 10:15:09 WARN api Requête lente (812 ms)
    2026-12-07 10:16:00 ERROR db Délai dépassé
    ceci n'est pas une ligne de journal
    2026-12-07 10:16:01 INFO api Nouvelle tentative
    2026-12-07 10:16:02 ERROR api Erreur 500 sur /projets
    2026-12-07 10:16:05 INFO web Page servie
'''
LOG_HID = '''
    2026-12-08 08:00:00 INFO zeta ok
    2026-12-08 08:00:01 INFO alpha ok
    2026-12-08 08:00:02 TRACE alpha trop bavard

    2026-12-08 08:00:03 INFO beta
    incomplet
'''
P.append(project(
    'analyseur-logs', 2, 'Analyseur de journaux',
    'Lire des journaux de serveur, compter les niveaux, trouver la première erreur et les services les plus bavards.',
    '''
    Tout serveur écrit des **journaux** (*logs*). Savoir les analyser rapidement est un réflexe d’administrateur et de développeur.

    Chaque ligne a la forme `date heure NIVEAU service message…`, avec un niveau parmi `ERROR`, `WARN`, `INFO` et `DEBUG`. Les lignes mal formées (moins de 4 champs ou niveau inconnu) sont ignorées mais comptées ; les lignes vides ne comptent pas.

    Tu utiliseras `split`, les dictionnaires, `collections.Counter` et le tri avec une clé.
    ''',
    ['Découper des lignes de texte', 'Compter avec un dictionnaire ou un Counter', 'Trier avec une clé composée', 'Formater la sortie avec des f-strings'],
    ['Lire toute l’entrée standard', 'Aucune bibliothèque externe'],
    ['python'], [
        step('logs-niveaux', 'Compter les niveaux',
             '''
             Affiche le nombre de lignes de chaque niveau, **toujours dans cet ordre**, puis le nombre de lignes ignorées :

             ```
             ERROR : 2
             WARN : 1
             INFO : 3
             DEBUG : 1
             Lignes ignorées : 1
             ```
             ''', {'python': LOGS_1}, [LOG_IN], [LOG_HID],
             hints=['`ligne.split(maxsplit=4)` découpe en 5 morceaux au plus : le message reste entier.', 'Initialise un dictionnaire avec les 4 niveaux à 0.']),
        step('logs-rapport', 'Le rapport complet',
             '''
             Complète le rapport avec :

             - `Première erreur : heure service message` (ou `Première erreur : aucune`) ;
             - `Top services :` suivi des **3** services ayant le plus de lignes valides, sous la forme `1. api (4)`. En cas d’égalité, ordre alphabétique.
             ''', {'python': LOGS_2}, [LOG_IN], [LOG_HID],
             hints=['`sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))` trie par nombre décroissant puis par nom.', '`enumerate(..., start=1)` donne le rang.'], xp=50),
    ], track='python'))

VIE_1 = '''
    import sys

    def voisins(grille, l, c):
        n = 0
        for dl in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dl == dc == 0:
                    continue
                ll, cc = l + dl, c + dc
                if 0 <= ll < len(grille) and 0 <= cc < len(grille[0]) and grille[ll][cc] == '#':
                    n += 1
        return n

    def generation(grille):
        suivante = []
        for l in range(len(grille)):
            rangee = ''
            for c in range(len(grille[0])):
                n = voisins(grille, l, c)
                vivante = grille[l][c] == '#'
                rangee += '#' if n == 3 or (vivante and n == 2) else '.'
            suivante.append(rangee)
        return suivante

    lignes = sys.stdin.read().split()
    n = int(lignes[0])
    grille = lignes[1:]
    for _ in range(n):
        grille = generation(grille)
    print('\\n'.join(grille))
'''
VIE_2 = '''
    import sys

    def voisins(grille, l, c, tore):
        h, w = len(grille), len(grille[0])
        n = 0
        for dl in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dl == dc == 0:
                    continue
                ll, cc = l + dl, c + dc
                if tore:
                    ll, cc = ll % h, cc % w
                elif not (0 <= ll < h and 0 <= cc < w):
                    continue
                if grille[ll][cc] == '#':
                    n += 1
        return n

    def generation(grille, tore):
        return [''.join('#' if (n := voisins(grille, l, c, tore)) == 3 or (grille[l][c] == '#' and n == 2) else '.'
                        for c in range(len(grille[0])))
                for l in range(len(grille))]

    mots = sys.stdin.read().split()
    n, tore = int(mots[0]), mots[1] == 'tore'
    grille = mots[2:]
    vues = [grille]
    for g in range(1, n + 1):
        grille = generation(grille, tore)
        if grille == vues[-1]:
            print(f"Stable à la génération {g - 1}")
            break
        vues.append(grille)
    print('\\n'.join(grille))
    print(f"Population : {sum(r.count('#') for r in grille)}")
'''
P.append(project(
    'jeu-de-la-vie', 3, 'Jeu de la vie',
    'L’automate cellulaire de Conway : des règles simples, des motifs étonnants.',
    '''
    Le **jeu de la vie** de John Conway est une grille de cellules vivantes (`#`) ou mortes (`.`). À chaque génération, toutes les cellules changent **en même temps** :

    - une cellule vivante avec **2 ou 3** voisines vivantes survit, sinon elle meurt ;
    - une cellule morte avec **exactement 3** voisines vivantes naît.

    Chaque cellule a 8 voisines (diagonales comprises). Des règles minuscules donnent des oscillateurs, des vaisseaux qui se déplacent… et même un ordinateur complet !
    ''',
    ['Manipuler une grille (liste de chaînes)', 'Calculer une nouvelle grille sans modifier l’ancienne', 'Gérer les bords (normaux ou en tore)', 'Détecter un état stable'],
    ['La grille suivante est calculée entièrement à partir de la précédente'],
    ['python'], [
        step('vie-generations', 'Faire évoluer la grille',
             '''
             L’entrée contient le nombre de générations `N`, puis la grille ligne par ligne. Les cellules hors de la grille sont mortes.

             Affiche la grille après `N` générations.
             ''', {'python': VIE_1},
             ['1\n.....\n..#..\n..#..\n..#..\n.....', '4\n......\n..#...\n...#..\n.###..\n......\n......'],
             ['0\n#.\n.#', '2\n##\n##'],
             hints=['Ne modifie jamais la grille en cours de calcul : construis une nouvelle liste.', 'Compte les 8 voisines en vérifiant les bords.']),
        step('vie-tore', 'Monde torique et stabilité',
             '''
             La première ligne devient `N mode`, avec `mode` valant `bord` (comme avant) ou `tore` : la grille se referme sur elle-même (la colonne de droite touche celle de gauche, la ligne du bas celle du haut).

             - Si une génération est identique à la précédente, affiche `Stable à la génération g` (où `g` est la génération déjà stable) et arrête-toi.
             - Termine toujours par la grille puis `Population : k` (nombre de cellules vivantes).
             ''', {'python': VIE_2},
             ['8 tore\n......\n..#...\n...#..\n.###..\n......\n......', '5 bord\n.....\n.##..\n.##..\n.....'],
             ['3 tore\n#...\n....\n....\n...#', '2 bord\n...\n.#.\n...'],
             hints=['Avec le modulo, `(l + dl) % hauteur` revient au début quand on dépasse.', 'Garde la grille précédente pour la comparer à la nouvelle.'], xp=50),
    ], track='python'))

# ========================================================================= PHP
GAB_1 = r'''
    <?php
    $lignes = file('php://stdin', FILE_IGNORE_NEW_LINES);
    $vars = [];
    $i = 0;
    for (; $i < count($lignes) && trim($lignes[$i]) !== '---'; $i++) {
        $p = strpos($lignes[$i], '=');
        if ($p === false) continue;
        $vars[trim(substr($lignes[$i], 0, $p))] = trim(substr($lignes[$i], $p + 1));
    }
    $gabarit = implode("\n", array_slice($lignes, $i + 1));
    echo preg_replace_callback('/\{\{\s*(\w+)\s*\}\}/', fn($m) => $vars[$m[1]] ?? '', $gabarit), "\n";
'''
GAB_2 = r'''
    <?php
    $lignes = file('php://stdin', FILE_IGNORE_NEW_LINES);
    $vars = [];
    $i = 0;
    for (; $i < count($lignes) && trim($lignes[$i]) !== '---'; $i++) {
        $p = strpos($lignes[$i], '=');
        if ($p === false) continue;
        $vars[trim(substr($lignes[$i], 0, $p))] = trim(substr($lignes[$i], $p + 1));
    }
    $gabarit = implode("\n", array_slice($lignes, $i + 1));

    function appliquer(string $valeur, string $filtre): string {
        return match ($filtre) {
            'majuscules' => strtoupper($valeur),
            'minuscules' => strtolower($valeur),
            'capitale' => ucfirst(strtolower($valeur)),
            'longueur' => (string) strlen($valeur),
            'inverse' => strrev($valeur),
            default => "[filtre inconnu : $filtre]",
        };
    }

    $remplacer = function (array $m) use ($vars): string {
        $morceaux = array_map('trim', explode('|', $m[1]));
        $nom = array_shift($morceaux);
        $defaut = null;
        if (preg_match('/^(\w+)\s*\?\?\s*"([^"]*)"$/', $nom, $d)) {
            [$nom, $defaut] = [$d[1], $d[2]];
        }
        $valeur = $vars[$nom] ?? $defaut ?? '';
        foreach ($morceaux as $filtre) {
            $valeur = appliquer($valeur, $filtre);
        }
        return $valeur;
    };
    echo preg_replace_callback('/\{\{(.*?)\}\}/', $remplacer, $gabarit), "\n";
'''
P.append(project(
    'moteur-gabarits', 2, 'Moteur de gabarits',
    'Remplacer des variables dans un modèle de page, avec des filtres et des valeurs par défaut — comme Twig ou Blade.',
    '''
    Les frameworks PHP (Symfony avec **Twig**, Laravel avec **Blade**) séparent le code de la présentation grâce à des **gabarits** : du texte contenant des emplacements comme `{{ nom }}`.

    L’entrée commence par des variables `nom = valeur`, une par ligne, puis une ligne `---`, puis le gabarit à remplir.
    ''',
    ['Lire et découper l’entrée', 'Utiliser les tableaux associatifs', 'Remplacer avec preg_replace_callback', 'Chaîner des transformations'],
    ['PHP 8 (match, fonctions fléchées)', 'Pas de bibliothèque externe'],
    ['php'], [
        step('gab-variables', 'Remplacer les variables',
             '''
             Remplace chaque `{{ nom }}` (espaces facultatifs autour du nom) par la valeur de la variable. Une variable inconnue est remplacée par une chaîne vide.
             ''', {'php': GAB_1},
             ['prenom = Kiri\nlangage = PHP\n---\nBonjour {{ prenom }} !\nTu apprends le {{langage}} avec {{ prenom }}.',
              'site = Codemori\n---\n<title>{{ site }}</title>\n<p>{{ inconnue }}</p>'],
             ['a = 1\nb = 2\n---\n{{a}}+{{ b }}={{ c }}'],
             hints=['`strpos($ligne, \'=\')` trouve le séparateur ; `trim` retire les espaces.', 'L’expression régulière `/\\{\\{\\s*(\\w+)\\s*\\}\\}/` capture le nom.']),
        step('gab-filtres', 'Filtres et valeurs par défaut',
             '''
             Ajoute :

             - des **filtres** chaînables : `{{ nom | majuscules }}`, `minuscules`, `capitale` (première lettre en majuscule, le reste en minuscules), `longueur`, `inverse` ;
             - un filtre inconnu produit `[filtre inconnu : nom-du-filtre]` ;
             - une **valeur par défaut** : `{{ ville ?? "Paris" }}` si la variable n’existe pas.

             Les valeurs des tests sont en ASCII.
             ''', {'php': GAB_2},
             ['nom = kiri\n---\n{{ nom | majuscules }} / {{ nom | capitale }} / {{ nom | longueur }}\n{{ ville ?? "Paris" | majuscules }}',
              'mot = Codemori\n---\n{{ mot | inverse | majuscules }} {{ mot | brillant }}'],
             ['x = HeLLo\n---\n{{x|minuscules}}-{{ y ?? "vide" }}-{{ x | capitale | longueur }}'],
             hints=['Découpe le contenu des accolades sur `|` : le premier morceau est la variable, les suivants les filtres.', '`match` rend le choix du filtre très lisible.'], xp=50),
    ], track='php'))

ROUTE_1 = r'''
    <?php
    $lignes = file('php://stdin', FILE_IGNORE_NEW_LINES);
    $routes = [];
    $i = 0;
    for (; $i < count($lignes) && trim($lignes[$i]) !== '---'; $i++) {
        $t = preg_split('/\s+/', trim($lignes[$i]));
        if (count($t) === 3) $routes[] = $t;
    }

    function correspond(string $modele, string $chemin): ?array {
        $a = explode('/', trim($modele, '/'));
        $b = explode('/', trim($chemin, '/'));
        if (count($a) !== count($b)) return null;
        $params = [];
        foreach ($a as $k => $morceau) {
            if (preg_match('/^\{(\w+)\}$/', $morceau, $m)) {
                if ($b[$k] === '') return null;
                $params[$m[1]] = $b[$k];
            } elseif ($morceau !== $b[$k]) {
                return null;
            }
        }
        return $params;
    }

    foreach (array_slice($lignes, $i + 1) as $requete) {
        $t = preg_split('/\s+/', trim($requete));
        if (count($t) !== 2) continue;
        [$methode, $chemin] = $t;
        $trouve = null;
        $autreMethode = false;
        foreach ($routes as [$m, $modele, $action]) {
            $p = correspond($modele, $chemin);
            if ($p === null) continue;
            if ($m !== $methode) { $autreMethode = true; continue; }
            $trouve = [$action, $p];
            break;
        }
        if ($trouve) {
            $sortie = $trouve[0];
            foreach ($trouve[1] as $k => $v) $sortie .= " $k=$v";
            echo $sortie, "\n";
        } else {
            echo $autreMethode ? "405 Méthode non autorisée\n" : "404 Page introuvable\n";
        }
    }
'''
ROUTE_2 = r'''
    <?php
    $lignes = file('php://stdin', FILE_IGNORE_NEW_LINES);
    $routes = [];
    $i = 0;
    for (; $i < count($lignes) && trim($lignes[$i]) !== '---'; $i++) {
        $t = preg_split('/\s+/', trim($lignes[$i]));
        if (count($t) === 3) $routes[] = $t;
    }

    const TYPES = ['nombre' => '/^\d+$/', 'mot' => '/^[a-z0-9-]+$/'];

    function correspond(string $modele, string $chemin): ?array {
        $a = explode('/', trim($modele, '/'));
        $b = explode('/', trim($chemin, '/'));
        if (count($a) !== count($b)) return null;
        $params = [];
        foreach ($a as $k => $morceau) {
            if (preg_match('/^\{(\w+)(?::(\w+))?\}$/', $morceau, $m)) {
                if ($b[$k] === '') return null;
                if (isset($m[2]) && !preg_match(TYPES[$m[2]] ?? '/^$/', $b[$k])) return null;
                $params[$m[1]] = $b[$k];
            } elseif ($morceau !== $b[$k]) {
                return null;
            }
        }
        return $params;
    }

    $requetes = array_slice($lignes, $i + 1);
    $stats = ['200' => 0, '404' => 0, '405' => 0];
    foreach ($requetes as $requete) {
        $t = preg_split('/\s+/', trim($requete));
        if (count($t) !== 2) continue;
        [$methode, $chemin] = $t;
        $chemin = explode('?', $chemin)[0];
        $trouve = null;
        $autorisees = [];
        foreach ($routes as [$m, $modele, $action]) {
            $p = correspond($modele, $chemin);
            if ($p === null) continue;
            if ($m !== $methode) { $autorisees[] = $m; continue; }
            $trouve ??= [$action, $p];
        }
        if ($trouve) {
            $stats['200']++;
            $sortie = $trouve[0];
            foreach ($trouve[1] as $k => $v) $sortie .= " $k=$v";
            echo $sortie, "\n";
        } elseif ($autorisees) {
            $stats['405']++;
            $autorisees = array_unique($autorisees);
            sort($autorisees);
            echo "405 Méthode non autorisée (", implode(', ', $autorisees), ")\n";
        } else {
            $stats['404']++;
            echo "404 Page introuvable\n";
        }
    }
    echo "Bilan : {$stats['200']} servies, {$stats['404']} introuvables, {$stats['405']} refusées\n";
'''
ROUTES = '''
    GET / accueil
    GET /articles listerArticles
    POST /articles creerArticle
    GET /articles/{id} afficherArticle
    GET /auteurs/{auteur}/articles/{id} articleDeAuteur
    ---
'''
P.append(project(
    'routeur-url', 3, 'Routeur d’URL',
    'Associer chaque requête HTTP à la bonne action, avec paramètres, contraintes et erreurs 404/405 — le cœur de tout framework web.',
    '''
    Quand une requête `GET /articles/42` arrive, un framework comme Symfony ou Laravel doit trouver **quelle fonction l’exécute** : c’est le rôle du **routeur**.

    L’entrée commence par des routes `MÉTHODE /modele/{parametre} action`, puis une ligne `---`, puis des requêtes `MÉTHODE /chemin`. Les routes sont testées **dans l’ordre** : la première qui correspond gagne.
    ''',
    ['Découper un chemin en segments', 'Extraire des paramètres nommés', 'Distinguer 404 et 405', 'Valider des paramètres avec des expressions régulières'],
    ['PHP 8', 'Pas de framework'],
    ['php'], [
        step('route-base', 'Trouver la bonne route',
             '''
             Pour chaque requête, affiche :

             - l’action suivie des paramètres dans l’ordre du modèle : `afficherArticle id=42` ;
             - `405 Méthode non autorisée` si le chemin correspond à une route mais avec une autre méthode ;
             - `404 Page introuvable` sinon.
             ''', {'php': ROUTE_1},
             [ROUTES + 'GET /\nGET /articles/42\nPOST /articles\nDELETE /articles/42\nGET /auteurs/kiri/articles/7\nGET /contact'],
             [ROUTES + 'GET /articles/\nPUT /articles\nGET /auteurs/ada/articles'],
             hints=['`explode(\'/\', trim($chemin, \'/\'))` donne les segments.', 'Un segment `{nom}` accepte n’importe quelle valeur non vide.']),
        step('route-contraintes', 'Contraintes, chaîne de requête et bilan',
             '''
             Améliore ton routeur :

             - un paramètre peut avoir un type : `{id:nombre}` (chiffres uniquement) ou `{slug:mot}` (minuscules, chiffres et tirets). Un type inconnu ne correspond jamais ;
             - la **chaîne de requête** est ignorée : `/articles?page=2` équivaut à `/articles` ;
             - la réponse 405 liste les méthodes autorisées, triées et sans doublon : `405 Méthode non autorisée (GET, POST)` ;
             - termine par `Bilan : X servies, Y introuvables, Z refusées`.
             ''', {'php': ROUTE_2},
             ['GET /articles listerArticles\nPOST /articles creerArticle\nGET /articles/{id:nombre} afficherArticle\nGET /articles/{slug:mot} articleParSlug\nDELETE /articles/{id:nombre} supprimerArticle\n---\nGET /articles?page=2\nGET /articles/42\nGET /articles/mon-premier-article\nGET /articles/Majuscules\nPUT /articles\nPATCH /articles/3'],
             ['GET /a/{x:couleur} inconnu\nGET /a/{x} attrapeTout\n---\nGET /a/rouge\nPOST /a/rouge?x=1'],
             hints=['Capture le type avec `/^\\{(\\w+)(?::(\\w+))?\\}$/`.', '`explode(\'?\', $chemin)[0]` retire la chaîne de requête.'], xp=50),
    ], track='php'))

# ========================================================================= WEB
PORTFOLIO_START = code('''
    <!DOCTYPE html>
    <html lang="fr">
    <head>
      <meta charset="UTF-8">
      <meta name="viewport" content="width=device-width, initial-scale=1">
      <title>Mon portfolio</title>
    </head>
    <body>
      <!-- À toi de jouer ! -->
    </body>
    </html>
''')
PORTFOLIO_1 = '''
    <!DOCTYPE html>
    <html lang="fr">
    <head>
      <meta charset="UTF-8">
      <meta name="viewport" content="width=device-width, initial-scale=1">
      <title>Kiri — portfolio</title>
    </head>
    <body>
      <header>
        <h1>Kiri</h1>
        <nav>
          <a href="#projets">Projets</a>
          <a href="#competences">Compétences</a>
          <a href="#contact">Contact</a>
        </nav>
      </header>
      <main>
        <section id="projets">
          <h2>Mes projets</h2>
          <article>
            <img src="calculatrice.png" alt="Capture de la calculatrice">
            <h3>Calculatrice</h3>
            <p>Une calculatrice en ligne de commande.</p>
          </article>
          <article>
            <img src="vie.png" alt="Le jeu de la vie en action">
            <h3>Jeu de la vie</h3>
            <p>L’automate de Conway en Python.</p>
          </article>
          <article>
            <img src="routeur.png" alt="Schéma du routeur">
            <h3>Routeur d’URL</h3>
            <p>Le cœur d’un framework PHP.</p>
          </article>
        </section>
        <section id="competences">
          <h2>Compétences</h2>
          <ul>
            <li>HTML et CSS</li>
            <li>Python</li>
            <li>PHP</li>
          </ul>
        </section>
      </main>
      <footer id="contact">
        <a href="mailto:kiri@exemple.fr">kiri@exemple.fr</a>
      </footer>
    </body>
    </html>
'''
PORTFOLIO_CHECKS_1 = [
    {'type': 'doctype', 'message': 'Le document commence par <!DOCTYPE html>'},
    {'type': 'lang', 'message': 'La langue de la page est indiquée (attribut lang)'},
    {'type': 'count', 'selector': 'header h1', 'min': 1, 'max': 1, 'message': 'Un seul titre h1, dans le header'},
    {'type': 'count', 'selector': 'header nav a', 'min': 3, 'message': 'Une navigation d’au moins 3 liens dans le header'},
    {'type': 'count', 'selector': 'main section#projets article', 'min': 3, 'message': 'Au moins 3 projets (article) dans la section #projets'},
    {'type': 'count', 'selector': 'article h3', 'min': 3, 'message': 'Chaque projet a un titre h3'},
    {'type': 'attr', 'selector': 'article img', 'name': 'alt', 'value': '*', 'message': 'Les images des projets ont un texte alternatif'},
    {'type': 'exists', 'selector': 'footer a[href^="mailto:"]', 'message': 'Un lien de contact mailto: dans le footer'},
]
PORTFOLIO_2 = PORTFOLIO_1.replace('''      <title>Kiri — portfolio</title>
    </head>''', '''      <title>Kiri — portfolio</title>
      <style>
        :root { --accent: #6366f1; }
        * { box-sizing: border-box; }
        body { margin: 0; font-family: system-ui, sans-serif; color: #1e293b; }
        header { display: flex; justify-content: space-between; align-items: center; padding: 1rem 2rem; background: #0f172a; color: white; }
        nav { display: flex; gap: 1rem; }
        nav a { color: white; text-decoration: none; }
        nav a:hover { color: var(--accent); }
        main { max-width: 960px; margin: 0 auto; padding: 2rem; }
        #projets { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 1.5rem; }
        #projets h2 { grid-column: 1 / -1; }
        article { border-radius: 12px; box-shadow: 0 4px 16px rgb(0 0 0 / 0.1); overflow: hidden; transition: transform 0.2s; }
        article:hover { transform: translateY(-4px); }
        article img { width: 100%; display: block; }
        footer { text-align: center; padding: 2rem; }
      </style>
    </head>''')
PORTFOLIO_CHECKS_2 = PORTFOLIO_CHECKS_1 + [
    {'type': 'css', 'selector': 'body', 'property': 'font-family', 'message': 'Une police est choisie pour le body'},
    {'type': 'css', 'selector': 'header', 'property': 'display', 'value': 'flex', 'message': 'Le header est en flexbox'},
    {'type': 'css', 'selector': '#projets', 'property': 'display', 'value': 'grid', 'message': 'La section #projets est une grille CSS'},
    {'type': 'css', 'selector': '#projets', 'property': 'grid-template-columns', 'value': '/repeat|fr/', 'message': 'Les colonnes de la grille sont définies (repeat, fr…)'},
    {'type': 'css', 'selector': 'article', 'property': 'border-radius', 'message': 'Les cartes de projets ont des coins arrondis'},
]
P.append(project(
    'portfolio', 1, 'Mon portfolio',
    'Une page de présentation de tes projets : structure sémantique, puis mise en page avec Flexbox et Grid.',
    '''
    Un **portfolio** est la vitrine d’un développeur : qui tu es, ce que tu as construit, comment te contacter.

    Tu construis la page en deux temps : d’abord une **structure HTML sémantique** propre et accessible, puis une **mise en page moderne** en CSS (Flexbox pour l’en-tête, Grid pour les cartes de projets).
    ''',
    ['Structurer une page avec header, nav, main, section, article et footer', 'Rendre les images accessibles', 'Mettre en page avec Flexbox et Grid', 'Créer des cartes avec ombres et coins arrondis'],
    ['Un seul fichier HTML, CSS dans une balise <style>', 'Pas de framework CSS'],
    ['web'], [
        step('portfolio-structure', 'La structure',
             '''
             Crée la page avec :

             - un `header` contenant ton nom en `h1` et une `nav` d’au moins 3 liens ;
             - un `main` avec une `section id="projets"` contenant au moins 3 `article` (chacun avec une image décrite par `alt` et un titre `h3`) ;
             - un `footer` avec un lien `mailto:`.
             ''', {'web': PORTFOLIO_1}, checks=PORTFOLIO_CHECKS_1, starters={'web': PORTFOLIO_START},
             hints=['Les liens de navigation peuvent pointer vers des ancres : `href="#projets"`.', 'Un lien de courriel commence par `mailto:`.']),
        step('portfolio-style', 'La mise en page',
             '''
             Ajoute une balise `<style>` :

             - une police pour le `body` ;
             - un `header` en **flexbox** (nom à gauche, navigation à droite) ;
             - la section `#projets` en **grille** avec `grid-template-columns` (par exemple `repeat(auto-fit, minmax(240px, 1fr))` : la grille s’adapte toute seule aux petits écrans) ;
             - des cartes `article` aux coins arrondis (`border-radius`).
             ''', {'web': PORTFOLIO_2}, checks=PORTFOLIO_CHECKS_2, starters={'web': PORTFOLIO_1},
             hints=['`justify-content: space-between` écarte les deux éléments du header.', '`grid-column: 1 / -1` fait occuper toute la largeur au titre h2.'], xp=50),
    ], track='web'))

TARIFS_START = PORTFOLIO_START.replace('Mon portfolio', 'Nos offres')
TARIFS = '''
    <!DOCTYPE html>
    <html lang="fr">
    <head>
      <meta charset="UTF-8">
      <meta name="viewport" content="width=device-width, initial-scale=1">
      <title>Nos offres</title>
      <style>
        body { font-family: system-ui, sans-serif; background: #f8fafc; margin: 0; padding: 2rem; }
        .tarifs { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1.5rem; max-width: 960px; margin: 0 auto; }
        .offre { background: white; border-radius: 16px; padding: 1.5rem; text-align: center; box-shadow: 0 2px 8px rgb(0 0 0 / 0.08); }
        .offre ul { list-style: none; padding: 0; }
        .prix { font-size: 2.5rem; font-weight: 800; }
        .populaire { border: 3px solid #6366f1; transform: scale(1.05); }
        .bouton { display: inline-block; padding: 0.75rem 1.5rem; border-radius: 999px; background: #6366f1; color: white; text-decoration: none; }
        @media (max-width: 600px) { .populaire { transform: none; } }
      </style>
    </head>
    <body>
      <h1>Choisis ton offre</h1>
      <section class="tarifs">
        <article class="offre">
          <h2>Gratuit</h2>
          <p class="prix">0 €</p>
          <ul><li>Cours de base</li><li>5 exécutions par jour</li></ul>
          <a class="bouton" href="#gratuit">Commencer</a>
        </article>
        <article class="offre populaire">
          <h2>Premium</h2>
          <p class="prix">4,99 €</p>
          <ul><li>Tout illimité</li><li>Sans publicité</li><li>Badge Premium</li></ul>
          <a class="bouton" href="#premium">Essayer</a>
        </article>
        <article class="offre">
          <h2>Trimestre</h2>
          <p class="prix">12,50 €</p>
          <ul><li>3 mois de Premium</li><li>Meilleur prix</li></ul>
          <a class="bouton" href="#trimestre">Choisir</a>
        </article>
      </section>
    </body>
    </html>
'''
TARIFS_CHECKS = [
    {'type': 'doctype', 'message': 'Le document commence par <!DOCTYPE html>'},
    {'type': 'exists', 'selector': 'meta[name="viewport"]', 'message': 'La balise meta viewport est présente (indispensable sur mobile)'},
    {'type': 'count', 'selector': '.tarifs .offre', 'min': 3, 'message': 'Au moins 3 offres (.offre) dans .tarifs'},
    {'type': 'count', 'selector': '.offre h2', 'min': 3, 'message': 'Chaque offre a un titre h2'},
    {'type': 'count', 'selector': '.offre .prix', 'min': 3, 'message': 'Chaque offre affiche un .prix'},
    {'type': 'count', 'selector': '.offre .bouton', 'min': 3, 'message': 'Chaque offre a un bouton d’action (.bouton)'},
    {'type': 'count', 'selector': '.offre.populaire', 'min': 1, 'max': 1, 'message': 'Exactement une offre mise en avant (.populaire)'},
    {'type': 'css', 'selector': '.tarifs', 'property': 'display', 'value': '/grid|flex/', 'message': 'Les offres sont disposées en grille ou en flexbox'},
    {'type': 'css', 'selector': '.populaire', 'property': 'border', 'message': 'L’offre populaire a une bordure qui la distingue'},
    {'type': 'css', 'selector': '.offre', 'property': 'border-radius', 'message': 'Les cartes ont des coins arrondis'},
]
P.append(project(
    'page-tarifs', 2, 'Page de tarifs',
    'Le classique des sites web : trois offres côte à côte, une mise en avant, et une mise en page qui s’adapte au mobile.',
    '''
    Presque tous les services en ligne ont une **page de tarifs** : des cartes d’offres alignées, l’une d’elles mise en avant, un bouton d’action dans chacune.

    Tu dois produire une page propre et **responsive** : sur un téléphone, les cartes passent les unes sous les autres.
    ''',
    ['Construire des cartes réutilisables avec des classes', 'Mettre une offre en avant', 'Créer une grille responsive', 'Utiliser une media query'],
    ['Un seul fichier HTML, CSS dans une balise <style>'],
    ['web'], [
        step('tarifs-page', 'Trois offres',
             '''
             Crée une `section class="tarifs"` contenant au moins 3 `article class="offre"`. Chaque offre a un `h2`, un `p class="prix"` et un lien `class="bouton"`. Une seule offre porte aussi la classe `populaire`.

             En CSS :

             - `.tarifs` en grille ou flexbox ;
             - des cartes `.offre` aux coins arrondis ;
             - une **bordure** sur `.populaire`.

             N’oublie pas la balise `meta viewport`, sans laquelle le mobile affiche la page en tout petit.
             ''', {'web': TARIFS}, checks=TARIFS_CHECKS, starters={'web': TARIFS_START},
             hints=['`repeat(auto-fit, minmax(220px, 1fr))` passe automatiquement en une colonne sur petit écran.', 'Un élément peut avoir deux classes : `class="offre populaire"`.'], xp=50),
    ], track='web'))

# ==================================================================== HARDWARE
PORTES_PY_1 = '''
    import sys

    PORTES = {
        'ET': lambda a, b: a & b,
        'OU': lambda a, b: a | b,
        'XOU': lambda a, b: a ^ b,
        'NONET': lambda a, b: 1 - (a & b),
        'NONOU': lambda a, b: 1 - (a | b),
    }

    entrees, sorties, portes = [], [], []
    lignes = sys.stdin.read().splitlines()
    i = 0
    while i < len(lignes) and lignes[i].strip() != '---':
        t = lignes[i].split()
        i += 1
        if not t:
            continue
        if t[0] == 'ENTREES':
            entrees = t[1:]
        elif t[0] == 'SORTIES':
            sorties = t[1:]
        else:
            portes.append((t[0], t[2], t[3:]))  # nom = PORTE a [b]

    def evaluer(valeurs):
        v = dict(zip(entrees, valeurs))
        for nom, porte, args in portes:
            x = [v[a] for a in args]
            v[nom] = 1 - x[0] if porte == 'NON' else PORTES[porte](x[0], x[1])
        return v

    for ligne in lignes[i + 1:]:
        t = ligne.split()
        if not t:
            continue
        v = evaluer([int(c) for c in t])
        print(' '.join(f"{s}={v[s]}" for s in sorties))
'''
PORTES_PY_2 = PORTES_PY_1.replace('''    for ligne in lignes[i + 1:]:
        t = ligne.split()
        if not t:
            continue
        v = evaluer([int(c) for c in t])
        print(' '.join(f"{s}={v[s]}" for s in sorties))
''', '''    def table():
        print(' '.join(entrees) + ' | ' + ' '.join(sorties))
        n = len(entrees)
        for k in range(2 ** n):
            bits = [(k >> (n - 1 - j)) & 1 for j in range(n)]
            v = evaluer(bits)
            print(' '.join(str(b) for b in bits) + ' | ' + ' '.join(str(v[s]) for s in sorties))

    for ligne in lignes[i + 1:]:
        t = ligne.split()
        if not t:
            continue
        if t[0] == 'TABLE':
            table()
        elif t[0] == 'PORTES':
            print(f"{len(portes)} portes")
        else:
            v = evaluer([int(c) for c in t])
            print(' '.join(f"{s}={v[s]}" for s in sorties))
''')
PORTES_CPP_1 = '''
    #include <iostream>
    #include <map>
    #include <sstream>
    #include <string>
    #include <vector>
    using namespace std;

    struct Porte { string nom, type; vector<string> args; };

    vector<string> entrees, sorties;
    vector<Porte> portes;

    vector<string> mots(const string& s) {
        istringstream in(s);
        vector<string> t;
        string m;
        while (in >> m) t.push_back(m);
        return t;
    }

    map<string, int> evaluer(const vector<int>& valeurs) {
        map<string, int> v;
        for (size_t k = 0; k < entrees.size(); k++) v[entrees[k]] = valeurs[k];
        for (auto& p : portes) {
            int a = v[p.args[0]], b = p.args.size() > 1 ? v[p.args[1]] : 0;
            int r = 0;
            if (p.type == "NON") r = 1 - a;
            else if (p.type == "ET") r = a & b;
            else if (p.type == "OU") r = a | b;
            else if (p.type == "XOU") r = a ^ b;
            else if (p.type == "NONET") r = 1 - (a & b);
            else if (p.type == "NONOU") r = 1 - (a | b);
            v[p.nom] = r;
        }
        return v;
    }

    int main() {
        string ligne;
        while (getline(cin, ligne)) {
            auto t = mots(ligne);
            if (!t.empty() && t[0] == "---") break;
            if (t.empty()) continue;
            if (t[0] == "ENTREES") entrees.assign(t.begin() + 1, t.end());
            else if (t[0] == "SORTIES") sorties.assign(t.begin() + 1, t.end());
            else portes.push_back({t[0], t[2], vector<string>(t.begin() + 3, t.end())});
        }
        while (getline(cin, ligne)) {
            auto t = mots(ligne);
            if (t.empty()) continue;
            vector<int> valeurs;
            for (auto& c : t) valeurs.push_back(stoi(c));
            auto v = evaluer(valeurs);
            for (size_t k = 0; k < sorties.size(); k++)
                cout << (k ? " " : "") << sorties[k] << "=" << v[sorties[k]];
            cout << "\\n";
        }
    }
'''
PORTES_CPP_2 = PORTES_CPP_1.replace('''        while (getline(cin, ligne)) {
            auto t = mots(ligne);
            if (t.empty()) continue;
            vector<int> valeurs;''', '''        while (getline(cin, ligne)) {
            auto t = mots(ligne);
            if (t.empty()) continue;
            if (t[0] == "TABLE") {
                for (size_t k = 0; k < entrees.size(); k++) cout << (k ? " " : "") << entrees[k];
                cout << " |";
                for (auto& s : sorties) cout << " " << s;
                cout << "\\n";
                size_t n = entrees.size();
                for (int k = 0; k < (1 << n); k++) {
                    vector<int> bits;
                    for (size_t j = 0; j < n; j++) bits.push_back((k >> (n - 1 - j)) & 1);
                    auto v = evaluer(bits);
                    for (size_t j = 0; j < n; j++) cout << (j ? " " : "") << bits[j];
                    cout << " |";
                    for (auto& s : sorties) cout << " " << v[s];
                    cout << "\\n";
                }
                continue;
            }
            if (t[0] == "PORTES") {
                cout << portes.size() << " portes\\n";
                continue;
            }
            vector<int> valeurs;''')
ADD_COMPLET = '''
    ENTREES A B CIN
    SORTIES S COUT
    X1 = XOU A B
    S = XOU X1 CIN
    A1 = ET A B
    A2 = ET X1 CIN
    COUT = OU A1 A2
    ---
'''
DEMI = 'ENTREES A B\nSORTIES S C\nS = XOU A B\nC = ET A B\n---\n'
NAND_ONLY = 'ENTREES A B\nSORTIES NONA ETAB OUAB\nNONA = NONET A A\nN1 = NONET A B\nETAB = NONET N1 N1\nNB = NONET B B\nOUAB = NONET NONA NB\n---\n'
P.append(project(
    'simulateur-portes', 2, 'Simulateur de circuits logiques',
    'Décrire un circuit avec des portes logiques, le simuler et produire sa table de vérité — jusqu’à l’additionneur complet.',
    '''
    Un processeur n’est qu’un immense assemblage de **portes logiques**. Tu écris un simulateur qui lit la description d’un circuit et calcule ses sorties.

    Le circuit se décrit ainsi :

    ```
    ENTREES A B CIN
    SORTIES S COUT
    X1 = XOU A B
    S = XOU X1 CIN
    ...
    ---
    ```

    Portes disponibles : `ET`, `OU`, `XOU`, `NONET`, `NONOU` (2 entrées) et `NON` (1 entrée). Chaque porte n’utilise que des signaux déjà définis : on peut les évaluer dans l’ordre.
    ''',
    ['Représenter un circuit par une liste de portes', 'Évaluer des signaux dans l’ordre', 'Générer toutes les combinaisons binaires', 'Construire un additionneur à partir de portes'],
    ['Pas de bibliothèque externe', 'Les valeurs sont 0 ou 1'],
    ['python', 'cpp'], [
        step('portes-evaluer', 'Évaluer le circuit',
             '''
             Après la ligne `---`, chaque ligne donne les valeurs des entrées (dans l’ordre de `ENTREES`). Affiche les sorties : `S=0 COUT=1`.
             ''', {'python': PORTES_PY_1, 'cpp': PORTES_CPP_1},
             [ADD_COMPLET + '0 0 0\n1 0 0\n1 1 0\n1 1 1', DEMI + '0 1\n1 1'],
             [NAND_ONLY + '0 0\n0 1\n1 1'],
             hints=['Garde un dictionnaire signal → valeur : les entrées, puis chaque porte au fur et à mesure.', '`NON` a un seul argument, toutes les autres en ont deux.']),
        step('portes-table', 'Table de vérité',
             '''
             Ajoute deux commandes :

             - `TABLE` affiche la table de vérité complète : un en-tête `A B CIN | S COUT`, puis une ligne par combinaison, en comptant en binaire (la première entrée est le bit de poids fort) : `0 1 1 | 0 1` ;
             - `PORTES` affiche le nombre de portes du circuit : `5 portes`.
             ''', {'python': PORTES_PY_2, 'cpp': PORTES_CPP_2},
             [ADD_COMPLET + 'TABLE\nPORTES', DEMI + 'TABLE\n1 0'],
             [NAND_ONLY + 'TABLE'],
             hints=['Pour la combinaison `k`, le bit de l’entrée `j` vaut `(k >> (n - 1 - j)) & 1`.'], xp=50),
    ], track='hardware'))

# ====================================================================== OPENGL
RAST_PY_1 = '''
    import sys

    def arete(ax, ay, bx, by, px, py):
        return (bx - ax) * (py - ay) - (by - ay) * (px - ax)

    lignes = [l.split() for l in sys.stdin.read().splitlines() if l.strip()]
    w, h = int(lignes[0][0]), int(lignes[0][1])
    image = [['.'] * w for _ in range(h)]
    for t in lignes[1:]:
        x0, y0, x1, y1, x2, y2 = map(int, t[:6])
        c = t[6]
        if arete(x0, y0, x1, y1, x2, y2) == 0:
            continue  # triangle dégénéré
        for y in range(h):
            for x in range(w):
                px, py = x + 0.5, y + 0.5
                w0 = arete(x1, y1, x2, y2, px, py)
                w1 = arete(x2, y2, x0, y0, px, py)
                w2 = arete(x0, y0, x1, y1, px, py)
                if (w0 >= 0 and w1 >= 0 and w2 >= 0) or (w0 <= 0 and w1 <= 0 and w2 <= 0):
                    image[y][x] = c
    for rangee in image:
        print(''.join(rangee))
'''
RAST_PY_2 = '''
    import sys

    def arete(ax, ay, bx, by, px, py):
        return (bx - ax) * (py - ay) - (by - ay) * (px - ax)

    lignes = [l.split() for l in sys.stdin.read().splitlines() if l.strip()]
    w, h = int(lignes[0][0]), int(lignes[0][1])
    image = [['.'] * w for _ in range(h)]
    profondeur = [[float('inf')] * w for _ in range(h)]
    dessines = 0
    for t in lignes[1:]:
        x0, y0, z0, x1, y1, z1, x2, y2, z2 = map(int, t[:9])
        c = t[9]
        aire = arete(x0, y0, x1, y1, x2, y2)
        if aire == 0:
            continue
        for y in range(h):
            for x in range(w):
                px, py = x + 0.5, y + 0.5
                w0 = arete(x1, y1, x2, y2, px, py)
                w1 = arete(x2, y2, x0, y0, px, py)
                w2 = arete(x0, y0, x1, y1, px, py)
                if (w0 >= 0 and w1 >= 0 and w2 >= 0) or (w0 <= 0 and w1 <= 0 and w2 <= 0):
                    z = (w0 * z0 + w1 * z1 + w2 * z2) / aire
                    if z < profondeur[y][x]:
                        profondeur[y][x] = z
                        image[y][x] = c
                        dessines += 1
    for rangee in image:
        print(''.join(rangee))
    print(f"Fragments écrits : {dessines}")
'''
RAST_CPP_1 = '''
    #include <iostream>
    #include <sstream>
    #include <string>
    #include <vector>
    using namespace std;

    double arete(double ax, double ay, double bx, double by, double px, double py) {
        return (bx - ax) * (py - ay) - (by - ay) * (px - ax);
    }

    int main() {
        int w, h;
        cin >> w >> h;
        vector<string> image(h, string(w, '.'));
        int x0, y0, x1, y1, x2, y2;
        string c;
        while (cin >> x0 >> y0 >> x1 >> y1 >> x2 >> y2 >> c) {
            if (arete(x0, y0, x1, y1, x2, y2) == 0) continue;
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++) {
                    double px = x + 0.5, py = y + 0.5;
                    double w0 = arete(x1, y1, x2, y2, px, py);
                    double w1 = arete(x2, y2, x0, y0, px, py);
                    double w2 = arete(x0, y0, x1, y1, px, py);
                    if ((w0 >= 0 && w1 >= 0 && w2 >= 0) || (w0 <= 0 && w1 <= 0 && w2 <= 0)) image[y][x] = c[0];
                }
        }
        for (auto& r : image) cout << r << "\\n";
    }
'''
RAST_CPP_2 = '''
    #include <iostream>
    #include <limits>
    #include <string>
    #include <vector>
    using namespace std;

    double arete(double ax, double ay, double bx, double by, double px, double py) {
        return (bx - ax) * (py - ay) - (by - ay) * (px - ax);
    }

    int main() {
        int w, h;
        cin >> w >> h;
        vector<string> image(h, string(w, '.'));
        vector<vector<double>> profondeur(h, vector<double>(w, numeric_limits<double>::infinity()));
        long dessines = 0;
        int x0, y0, z0, x1, y1, z1, x2, y2, z2;
        string c;
        while (cin >> x0 >> y0 >> z0 >> x1 >> y1 >> z1 >> x2 >> y2 >> z2 >> c) {
            double aire = arete(x0, y0, x1, y1, x2, y2);
            if (aire == 0) continue;
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++) {
                    double px = x + 0.5, py = y + 0.5;
                    double w0 = arete(x1, y1, x2, y2, px, py);
                    double w1 = arete(x2, y2, x0, y0, px, py);
                    double w2 = arete(x0, y0, x1, y1, px, py);
                    if ((w0 >= 0 && w1 >= 0 && w2 >= 0) || (w0 <= 0 && w1 <= 0 && w2 <= 0)) {
                        double z = (w0 * z0 + w1 * z1 + w2 * z2) / aire;
                        if (z < profondeur[y][x]) {
                            profondeur[y][x] = z;
                            image[y][x] = c[0];
                            dessines++;
                        }
                    }
                }
        }
        for (auto& r : image) cout << r << "\\n";
        cout << "Fragments écrits : " << dessines << "\\n";
    }
'''
P.append(project(
    'rasteriseur-ascii', 3, 'Rastériseur en ASCII',
    'Ce que fait le GPU entre le vertex shader et le fragment shader : transformer des triangles en pixels, avec un tampon de profondeur.',
    '''
    Quand OpenGL dessine un triangle, l’étape de **rastérisation** décide quels pixels il recouvre. Tu la recodes toi-même, avec des caractères à la place des couleurs.

    On utilise les **fonctions d’arête** : pour l’arête de `A` à `B` et le point `P`,

    `E(A, B, P) = (Bx − Ax) × (Py − Ay) − (By − Ay) × (Px − Ax)`

    Le centre du pixel `(x + 0,5 ; y + 0,5)` est dans le triangle si les trois valeurs `E(v1, v2, P)`, `E(v2, v0, P)`, `E(v0, v1, P)` sont toutes **≥ 0** ou toutes **≤ 0** (les deux sens de rotation sont acceptés). La ligne `y = 0` est en haut.
    ''',
    ['Parcourir une image pixel par pixel', 'Tester l’appartenance à un triangle avec les fonctions d’arête', 'Interpoler une valeur avec les coordonnées barycentriques', 'Implémenter un tampon de profondeur (z-buffer)'],
    ['Pas de bibliothèque graphique', 'Calculs en nombres à virgule (double)'],
    ['python', 'cpp'], [
        step('rast-triangles', 'Remplir des triangles',
             '''
             L’entrée commence par `largeur hauteur`, puis une ligne par triangle : `x0 y0 x1 y1 x2 y2 caractère`. Le fond est `.`. Les triangles sont dessinés dans l’ordre (le dernier recouvre les autres). Un triangle d’aire nulle est ignoré.
             ''', {'python': RAST_PY_1, 'cpp': RAST_CPP_1},
             ['12 6\n0 0 12 0 0 6 #', '16 8\n1 1 14 2 6 7 A\n8 0 15 7 8 7 B'],
             ['5 3\n0 0 5 0 5 3 *\n0 0 2 2 4 4 X'],
             hints=['Calcule les trois fonctions d’arête avec le centre du pixel.', 'Si l’aire `E(v0, v1, v2)` vaut 0, les trois sommets sont alignés.']),
        step('rast-profondeur', 'Le tampon de profondeur',
             '''
             Chaque sommet a maintenant une profondeur : `x0 y0 z0 x1 y1 z1 x2 y2 z2 caractère`.

             Pour chaque pixel couvert, calcule `z = (w0 × z0 + w1 × z1 + w2 × z2) / aire` (avec `aire = E(v0, v1, v2)`). Le pixel n’est écrit que si `z` est **strictement plus petit** que la profondeur déjà enregistrée (au départ : l’infini). C’est le test de profondeur de `glEnable(GL_DEPTH_TEST)`.

             Termine par `Fragments écrits : n` (nombre total d’écritures de pixels).
             ''', {'python': RAST_PY_2, 'cpp': RAST_CPP_2},
             ['16 8\n0 0 5 16 0 5 0 8 5 A\n4 0 1 12 8 9 4 8 9 B', '10 5\n0 0 9 10 0 9 0 5 9 F\n0 0 1 10 0 1 0 5 1 N'],
             ['6 4\n0 0 3 6 0 3 0 4 3 X\n0 0 3 6 0 3 0 4 3 Y\n1 1 0 5 1 0 1 3 0 Z'],
             hints=['Garde un tableau de profondeurs de la même taille que l’image.', 'Comme `w0 + w1 + w2 = aire`, diviser par l’aire donne une moyenne pondérée des profondeurs.'], xp=60),
    ], track='opengl'))

# ====================================================================== VULKAN
VK_PY_1 = '''
    import sys

    mots = sys.stdin.read().split()
    f, n = int(mots[0]), int(mots[1])
    temps = [(int(mots[2 + 2 * i]), int(mots[3 + 2 * i])) for i in range(n)]

    fin_cpu, fin_gpu = [], []
    for i, (c, g) in enumerate(temps):
        debut_cpu = fin_cpu[-1] if fin_cpu else 0
        if i >= f:
            debut_cpu = max(debut_cpu, fin_gpu[i - f])  # vkWaitForFences
        fin_cpu.append(debut_cpu + c)
        debut_gpu = max(fin_cpu[i], fin_gpu[-1] if fin_gpu else 0)
        fin_gpu.append(debut_gpu + g)
        print(f"Image {i} : CPU {debut_cpu}-{fin_cpu[i]} | GPU {debut_gpu}-{fin_gpu[i]}")
'''
VK_PY_2 = '''
    import sys

    mots = sys.stdin.read().split()
    f, n = int(mots[0]), int(mots[1])
    temps = [(int(mots[2 + 2 * i]), int(mots[3 + 2 * i])) for i in range(n)]

    fin_cpu, fin_gpu = [], []
    attente_cpu = 0
    gpu_occupe = 0
    for i, (c, g) in enumerate(temps):
        pret = fin_cpu[-1] if fin_cpu else 0
        debut_cpu = max(pret, fin_gpu[i - f]) if i >= f else pret
        attente_cpu += debut_cpu - pret
        fin_cpu.append(debut_cpu + c)
        debut_gpu = max(fin_cpu[i], fin_gpu[-1] if fin_gpu else 0)
        fin_gpu.append(debut_gpu + g)
        gpu_occupe += g
        print(f"Image {i} : CPU {debut_cpu}-{fin_cpu[i]} | GPU {debut_gpu}-{fin_gpu[i]}")

    total = fin_gpu[-1]
    print(f"Temps total : {total}")
    print(f"Attente CPU : {attente_cpu}")
    print(f"GPU occupé : {gpu_occupe * 100 // total} %")
    print(f"Goulot : {'GPU' if attente_cpu > 0 else 'CPU'}")
'''
VK_CPP_1 = '''
    #include <algorithm>
    #include <iostream>
    #include <vector>
    using namespace std;

    int main() {
        int f, n;
        cin >> f >> n;
        vector<long> fin_cpu, fin_gpu;
        for (int i = 0; i < n; i++) {
            long c, g;
            cin >> c >> g;
            long debut_cpu = fin_cpu.empty() ? 0 : fin_cpu.back();
            if (i >= f) debut_cpu = max(debut_cpu, fin_gpu[i - f]);  // vkWaitForFences
            fin_cpu.push_back(debut_cpu + c);
            long debut_gpu = max(fin_cpu[i], fin_gpu.empty() ? 0L : fin_gpu.back());
            fin_gpu.push_back(debut_gpu + g);
            cout << "Image " << i << " : CPU " << debut_cpu << "-" << fin_cpu[i] << " | GPU " << debut_gpu << "-" << fin_gpu[i] << "\\n";
        }
    }
'''
VK_CPP_2 = '''
    #include <algorithm>
    #include <iostream>
    #include <vector>
    using namespace std;

    int main() {
        int f, n;
        cin >> f >> n;
        vector<long> fin_cpu, fin_gpu;
        long attente_cpu = 0, gpu_occupe = 0;
        for (int i = 0; i < n; i++) {
            long c, g;
            cin >> c >> g;
            long pret = fin_cpu.empty() ? 0 : fin_cpu.back();
            long debut_cpu = i >= f ? max(pret, fin_gpu[i - f]) : pret;
            attente_cpu += debut_cpu - pret;
            fin_cpu.push_back(debut_cpu + c);
            long debut_gpu = max(fin_cpu[i], fin_gpu.empty() ? 0L : fin_gpu.back());
            fin_gpu.push_back(debut_gpu + g);
            gpu_occupe += g;
            cout << "Image " << i << " : CPU " << debut_cpu << "-" << fin_cpu[i] << " | GPU " << debut_gpu << "-" << fin_gpu[i] << "\\n";
        }
        long total = fin_gpu.back();
        cout << "Temps total : " << total << "\\n";
        cout << "Attente CPU : " << attente_cpu << "\\n";
        cout << "GPU occupé : " << gpu_occupe * 100 / total << " %\\n";
        cout << "Goulot : " << (attente_cpu > 0 ? "GPU" : "CPU") << "\\n";
    }
'''
P.append(project(
    'images-en-vol', 3, 'Images en vol',
    'Simuler la synchronisation CPU/GPU de Vulkan : barrières (fences), MAX_FRAMES_IN_FLIGHT et goulot d’étranglement.',
    '''
    Dans une application Vulkan, le CPU **prépare** l’image suivante pendant que le GPU **dessine** les précédentes. Le nombre d’images préparées à l’avance est limité par `MAX_FRAMES_IN_FLIGHT` (souvent 2) : avant de réutiliser un emplacement, le CPU attend la **fence** de l’image qui l’occupait (`vkWaitForFences`).

    Tu simules cette chorégraphie. Pour l’image `i`, qui prend `c` unités de temps CPU et `g` unités GPU :

    - le CPU commence quand il a fini l’image précédente **et**, si `i ≥ F`, quand le GPU a terminé l’image `i − F` ;
    - le GPU commence quand le CPU a fini l’image `i` **et** que le GPU a fini l’image `i − 1` (il traite les images dans l’ordre).
    ''',
    ['Modéliser des dépendances entre tâches', 'Comprendre le rôle des fences et de MAX_FRAMES_IN_FLIGHT', 'Identifier un goulot d’étranglement CPU ou GPU'],
    ['Temps entiers', 'Pas de bibliothèque externe'],
    ['python', 'cpp'], [
        step('vk-chronologie', 'La chronologie',
             '''
             L’entrée contient `F N` (images en vol, nombre d’images), puis `N` lignes `c g`.

             Affiche pour chaque image : `Image 0 : CPU 0-3 | GPU 3-8`.
             ''', {'python': VK_PY_1, 'cpp': VK_CPP_1},
             ['2 5\n3 5\n3 5\n3 5\n3 5\n3 5', '1 3\n2 4\n2 4\n2 4'],
             ['3 4\n5 2\n5 2\n1 9\n1 1'],
             hints=['Garde deux listes : la fin CPU et la fin GPU de chaque image.', '`max(a, b)` exprime « attendre que les deux soient finis ».']),
        step('vk-bilan', 'Le bilan de performance',
             '''
             Après la chronologie, affiche :

             - `Temps total : t` (fin GPU de la dernière image) ;
             - `Attente CPU : a` (temps total passé par le CPU à attendre une fence) ;
             - `GPU occupé : p %` (temps GPU cumulé × 100 / temps total, arrondi vers le bas) ;
             - `Goulot : GPU` si le CPU a dû attendre au moins une fois, sinon `Goulot : CPU`.
             ''', {'python': VK_PY_2, 'cpp': VK_CPP_2},
             ['2 5\n3 5\n3 5\n3 5\n3 5\n3 5', '2 4\n6 2\n6 2\n6 2\n6 2'],
             ['1 3\n2 4\n2 4\n2 4', '3 6\n1 3\n1 3\n1 3\n1 3\n1 3\n1 3'],
             hints=['L’attente d’une image est la différence entre son début CPU et la fin CPU de l’image précédente.'], xp=50),
    ], track='vulkan'))

# ====================================================================== RÉSEAU
NET_PY_1 = '''
    import sys

    def vers_entier(ip):
        octets = ip.split('.')
        if len(octets) != 4 or not all(o.isdigit() and int(o) <= 255 for o in octets):
            raise ValueError
        n = 0
        for o in octets:
            n = n * 256 + int(o)
        return n

    def vers_texte(n):
        return '.'.join(str((n >> d) & 255) for d in (24, 16, 8, 0))

    def analyser(cidr):
        ip, _, prefixe = cidr.partition('/')
        if not prefixe.isdigit() or int(prefixe) > 32:
            raise ValueError
        return vers_entier(ip), int(prefixe)

    for ligne in sys.stdin.read().splitlines():
        ligne = ligne.strip()
        if not ligne:
            continue
        try:
            ip, p = analyser(ligne)
        except ValueError:
            print("Erreur : adresse invalide")
            continue
        masque = (0xFFFFFFFF << (32 - p)) & 0xFFFFFFFF
        reseau = ip & masque
        diffusion = reseau | (~masque & 0xFFFFFFFF)
        if p >= 31:
            premier, dernier = reseau, diffusion
        else:
            premier, dernier = reseau + 1, diffusion - 1
        print(f"Réseau : {vers_texte(reseau)}/{p}")
        print(f"Masque : {vers_texte(masque)}")
        print(f"Diffusion : {vers_texte(diffusion)}")
        print(f"Hôtes : {vers_texte(premier)} - {vers_texte(dernier)} ({dernier - premier + 1})")
'''
NET_PY_2 = NET_PY_1.replace('''    for ligne in sys.stdin.read().splitlines():
        ligne = ligne.strip()
        if not ligne:
            continue
        try:
            ip, p = analyser(ligne)
        except ValueError:
            print("Erreur : adresse invalide")
            continue
''', '''    def hotes(p):
        return 2 ** (32 - p) - 2 if p < 31 else 2 ** (32 - p)

    def decouper(cidr, nombre):
        ip, p = analyser(cidr)
        if nombre < 1 or nombre & (nombre - 1):
            print("Erreur : le nombre de sous-réseaux doit être une puissance de 2")
            return
        bits = nombre.bit_length() - 1
        if p + bits > 32:
            print("Erreur : découpage impossible")
            return
        masque = (0xFFFFFFFF << (32 - p)) & 0xFFFFFFFF
        base, q = ip & masque, p + bits
        for k in range(nombre):
            print(f"{k + 1}. {vers_texte(base + (k << (32 - q)))}/{q} ({hotes(q)} hôtes)")

    for ligne in sys.stdin.read().splitlines():
        t = ligne.split()
        if not t:
            continue
        try:
            if len(t) == 3 and t[1] == 'en' and t[2].isdigit():
                decouper(t[0], int(t[2]))
                continue
            if len(t) != 1:
                raise ValueError
            ip, p = analyser(t[0])
        except ValueError:
            print("Erreur : adresse invalide")
            continue
''')
NET_CPP_1 = '''
    #include <cstdint>
    #include <iostream>
    #include <sstream>
    #include <string>
    #include <vector>
    using namespace std;

    bool nombre(const string& s, long& v, long max) {
        if (s.empty() || s.size() > 3) return false;
        for (char c : s) if (c < '0' || c > '9') return false;
        v = stol(s);
        return v <= max;
    }

    bool analyser(const string& cidr, uint32_t& ip, int& p) {
        auto barre = cidr.find('/');
        if (barre == string::npos) return false;
        long pv;
        if (!nombre(cidr.substr(barre + 1), pv, 32)) return false;
        p = (int)pv;
        string reste = cidr.substr(0, barre);
        vector<string> octets;
        size_t debut = 0, pos;
        while ((pos = reste.find('.', debut)) != string::npos) {
            octets.push_back(reste.substr(debut, pos - debut));
            debut = pos + 1;
        }
        octets.push_back(reste.substr(debut));
        if (octets.size() != 4) return false;
        ip = 0;
        for (auto& o : octets) {
            long v;
            if (!nombre(o, v, 255)) return false;
            ip = ip * 256 + (uint32_t)v;
        }
        return true;
    }

    string texte(uint32_t n) {
        return to_string(n >> 24) + "." + to_string((n >> 16) & 255) + "." + to_string((n >> 8) & 255) + "." + to_string(n & 255);
    }

    int main() {
        string ligne;
        while (getline(cin, ligne)) {
            istringstream in(ligne);
            string cidr;
            if (!(in >> cidr)) continue;
            uint32_t ip;
            int p;
            if (!analyser(cidr, ip, p)) {
                cout << "Erreur : adresse invalide\\n";
                continue;
            }
            uint32_t masque = p == 0 ? 0 : 0xFFFFFFFFu << (32 - p);
            uint32_t reseau = ip & masque, diffusion = reseau | ~masque;
            uint32_t premier = p >= 31 ? reseau : reseau + 1, dernier = p >= 31 ? diffusion : diffusion - 1;
            cout << "Réseau : " << texte(reseau) << "/" << p << "\\n";
            cout << "Masque : " << texte(masque) << "\\n";
            cout << "Diffusion : " << texte(diffusion) << "\\n";
            cout << "Hôtes : " << texte(premier) << " - " << texte(dernier) << " (" << (uint64_t)(dernier - premier) + 1 << ")\\n";
        }
    }
'''
NET_CPP_2 = NET_CPP_1.replace('''    int main() {
        string ligne;
        while (getline(cin, ligne)) {
            istringstream in(ligne);
            string cidr;
            if (!(in >> cidr)) continue;
            uint32_t ip;
            int p;
            if (!analyser(cidr, ip, p)) {''', '''    uint64_t hotes(int p) {
        uint64_t n = 1ULL << (32 - p);
        return p < 31 ? n - 2 : n;
    }

    void decouper(uint32_t ip, int p, long nombre) {
        if (nombre < 1 || (nombre & (nombre - 1))) {
            cout << "Erreur : le nombre de sous-réseaux doit être une puissance de 2\\n";
            return;
        }
        int bits = 0;
        while ((1L << bits) < nombre) bits++;
        if (p + bits > 32) {
            cout << "Erreur : découpage impossible\\n";
            return;
        }
        uint32_t masque = p == 0 ? 0 : 0xFFFFFFFFu << (32 - p);
        uint32_t base = ip & masque;
        int q = p + bits;
        for (long k = 0; k < nombre; k++) {
            uint32_t sous = base + (uint32_t)((uint64_t)k << (32 - q));
            cout << k + 1 << ". " << texte(sous) << "/" << q << " (" << hotes(q) << " hôtes)\\n";
        }
    }

    int main() {
        string ligne;
        while (getline(cin, ligne)) {
            istringstream in(ligne);
            vector<string> t;
            string m;
            while (in >> m) t.push_back(m);
            if (t.empty()) continue;
            uint32_t ip;
            int p;
            bool decoupe = t.size() == 3 && t[1] == "en" && !t[2].empty() && t[2].find_first_not_of("0123456789") == string::npos;
            if ((t.size() != 1 && !decoupe) || !analyser(t[0], ip, p)) {
                cout << "Erreur : adresse invalide\\n";
                continue;
            }
            if (decoupe) {
                decouper(ip, p, stol(t[2]));
                continue;
            }
            if (false) {''')
P.append(project(
    'calculateur-sous-reseaux', 2, 'Calculateur de sous-réseaux',
    'L’outil de poche de l’administrateur réseau : adresse réseau, masque, diffusion, plage d’hôtes et découpage en sous-réseaux.',
    '''
    Tout administrateur a déjà calculé à la main une adresse de diffusion ou un nombre d’hôtes. Tu écris l’outil qui le fait pour lui, à partir de la notation **CIDR** (`192.168.1.52/24`).

    L’astuce : une adresse IPv4 est un **entier de 32 bits**. Le masque `/p` a ses `p` premiers bits à 1. Ensuite, tout n’est qu’opérations bit à bit :

    - réseau = adresse **ET** masque ;
    - diffusion = réseau **OU** (NON masque).
    ''',
    ['Convertir une adresse IPv4 en entier et inversement', 'Calculer un masque à partir d’un préfixe', 'Utiliser les opérateurs bit à bit', 'Découper un réseau en sous-réseaux'],
    ['Pas de bibliothèque réseau (ipaddress, inet_pton…)', 'Entiers non signés 32 bits en C++'],
    ['python', 'cpp'], [
        step('net-analyse', 'Analyser une adresse',
             '''
             Pour chaque ligne `a.b.c.d/p`, affiche :

             ```
             Réseau : 192.168.1.0/24
             Masque : 255.255.255.0
             Diffusion : 192.168.1.255
             Hôtes : 192.168.1.1 - 192.168.1.254 (254)
             ```

             - En `/31` et `/32`, toutes les adresses sont utilisables (liaisons point à point, RFC 3021) : la plage va du réseau à la diffusion.
             - Une entrée mal formée (octet > 255, préfixe > 32, pas de `/`…) affiche `Erreur : adresse invalide`.
             ''', {'python': NET_PY_1, 'cpp': NET_CPP_1},
             ['192.168.1.52/24\n10.20.30.40/8\n172.16.5.130/26', '82.67.147.236/32\n192.168.0.7/31\n300.1.1.1/24\n10.0.0.1'],
             ['0.0.0.0/0\n192.168.10.77/30\n1.2.3/24\n8.8.8.8/33'],
             hints=['Le masque `/p` vaut `0xFFFFFFFF << (32 - p)`, gardé sur 32 bits.', 'Attention au cas `/0` en C++ : décaler de 32 bits est indéfini.']),
        step('net-decoupe', 'Découper en sous-réseaux',
             '''
             Une ligne peut aussi être `a.b.c.d/p en n` : découpe le réseau en `n` sous-réseaux de même taille et liste-les :

             ```
             1. 192.168.1.0/26 (62 hôtes)
             2. 192.168.1.64/26 (62 hôtes)
             ```

             - `n` doit être une puissance de 2, sinon `Erreur : le nombre de sous-réseaux doit être une puissance de 2` ;
             - si le préfixe obtenu dépasse 32 : `Erreur : découpage impossible`.
             ''', {'python': NET_PY_2, 'cpp': NET_CPP_2},
             ['192.168.1.0/24 en 4\n10.0.0.0/8 en 2\n192.168.1.52/24', '172.16.0.0/16 en 3\n192.168.1.0/30 en 8\n192.168.1.0/30 en 2'],
             ['10.1.2.3/29 en 1\n10.0.0.0/24 en 16\nn/importe quoi'],
             hints=['Découper en `n = 2^b` ajoute `b` bits au préfixe.', 'Le k-ième sous-réseau commence à `base + k × 2^(32 − nouveau préfixe)`.'], xp=50),
    ], track='reseau'))

dump(P, sys.argv[1], 'Projets dédiés aux pistes (Python, PHP, HTML/CSS, Hardware, OpenGL, Vulkan, Réseau)')
print(f'{len(P)} projets écrits dans {sys.argv[1]}')
