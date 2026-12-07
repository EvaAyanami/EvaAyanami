"""
Ajoute les versions Python et PHP aux projets débutants (content/projects/1-debutant.yaml).
À lancer après proj_debutant.py :  python3 langues_debutant.py ../../content/projects/1-debutant.yaml
"""
import sys
import yaml
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from projgen import code  # noqa: E402  (installe aussi les représentations YAML)

STARTER_PY = code('''
    import sys

    for ligne in sys.stdin.read().splitlines():
        # À toi de jouer !
        pass
''')
STARTER_PHP = code('''
    <?php
    while (($ligne = fgets(STDIN)) !== false) {
        $ligne = rtrim($ligne, "\\r\\n");
        // À toi de jouer !
    }
''')

PY, PHP = {}, {}

# ------------------------------------------------------------------ Calculatrice
PY['calc-base'] = '''
    import sys

    def calculer(a, op, b):
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if op == "/":
            if b == 0:
                raise ValueError("division par zéro")
            q = abs(a) // abs(b)          # division tronquée vers zéro
            return q if (a >= 0) == (b >= 0) else -q
        raise ValueError("opérateur inconnu")

    for ligne in sys.stdin.read().splitlines():
        t = ligne.split()
        if len(t) != 3:
            continue
        try:
            print(calculer(int(t[0]), t[1], int(t[2])))
        except ValueError as e:
            print(f"Erreur : {e}")
'''
PHP['calc-base'] = '''
    <?php
    function calculer(int $a, string $op, int $b): int
    {
        return match ($op) {
            '+' => $a + $b,
            '-' => $a - $b,
            '*' => $a * $b,
            '/' => $b === 0 ? throw new Exception('division par zéro') : intdiv($a, $b),
            default => throw new Exception('opérateur inconnu'),
        };
    }

    while (($ligne = fgets(STDIN)) !== false) {
        $t = preg_split('/\\s+/', trim($ligne), -1, PREG_SPLIT_NO_EMPTY);
        if (count($t) !== 3) {
            continue;
        }
        try {
            echo calculer((int) $t[0], $t[1], (int) $t[2]), "\\n";
        } catch (Exception $e) {
            echo "Erreur : ", $e->getMessage(), "\\n";
        }
    }
'''
PY['calc-memoire'] = '''
    import sys

    def tronque(a, b):
        q = abs(a) // abs(b)
        return q if (a >= 0) == (b >= 0) else -q

    def calculer(a, op, b):
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if op in "/%" and len(op) == 1:
            if b == 0:
                raise ValueError("division par zéro")
            q = tronque(a, b)
            return q if op == "/" else a - q * b   # reste du signe du dividende
        if op == "^":
            if b < 0:
                raise ValueError("exposant négatif")
            return a ** b
        raise ValueError("opérateur inconnu")

    ans, reussis = 0, 0
    for ligne in sys.stdin.read().splitlines():
        t = ligne.split()
        if t == ["historique"]:
            print(f"{reussis} calcul(s) réussi(s)")
            continue
        if len(t) != 3:
            continue
        lire = lambda s: ans if s == "ans" else int(s)
        try:
            ans = calculer(lire(t[0]), t[1], lire(t[2]))
            reussis += 1
            print(ans)
        except ValueError as e:
            print(f"Erreur : {e}")
'''
PHP['calc-memoire'] = '''
    <?php
    function calculer(int $a, string $op, int $b): int
    {
        return match ($op) {
            '+' => $a + $b,
            '-' => $a - $b,
            '*' => $a * $b,
            '/', '%' => $b === 0 ? throw new Exception('division par zéro') : ($op === '/' ? intdiv($a, $b) : $a % $b),
            '^' => $b < 0 ? throw new Exception('exposant négatif') : (int) ($a ** $b),
            default => throw new Exception('opérateur inconnu'),
        };
    }

    $ans = 0;
    $reussis = 0;
    while (($ligne = fgets(STDIN)) !== false) {
        $t = preg_split('/\\s+/', trim($ligne), -1, PREG_SPLIT_NO_EMPTY);
        if ($t === ['historique']) {
            echo "$reussis calcul(s) réussi(s)\\n";
            continue;
        }
        if (count($t) !== 3) {
            continue;
        }
        $lire = fn(string $s): int => $s === 'ans' ? $ans : (int) $s;
        try {
            $ans = calculer($lire($t[0]), $t[1], $lire($t[2]));
            $reussis++;
            echo $ans, "\\n";
        } catch (Exception $e) {
            echo "Erreur : ", $e->getMessage(), "\\n";
        }
    }
'''

# ------------------------------------------------------------------ Températures
CONV_PY = '''
    def vers_celsius(v, u):
        return {"C": v, "F": (v - 32) * 5 / 9, "K": v - 273.15}.get(u)

    def depuis_celsius(c, u):
        return {"C": c, "F": c * 9 / 5 + 32, "K": c + 273.15}.get(u)
'''
PY['temp-conversion'] = '''
    import sys
''' + CONV_PY + '''
    for ligne in sys.stdin.read().splitlines():
        t = ligne.split()
        if len(t) != 3:
            continue
        c = vers_celsius(float(t[0]), t[1])
        r = None if c is None else depuis_celsius(c, t[2])
        print("Erreur : unité inconnue" if r is None else f"{r:.2f} {t[2]}")
'''
CONV_PHP = '''
    function versCelsius(float $v, string $u): ?float
    {
        return match ($u) { 'C' => $v, 'F' => ($v - 32) * 5 / 9, 'K' => $v - 273.15, default => null };
    }

    function depuisCelsius(float $c, string $u): ?float
    {
        return match ($u) { 'C' => $c, 'F' => $c * 9 / 5 + 32, 'K' => $c + 273.15, default => null };
    }
'''
PHP['temp-conversion'] = '''
    <?php
''' + CONV_PHP + '''
    while (($ligne = fgets(STDIN)) !== false) {
        $t = preg_split('/\\s+/', trim($ligne), -1, PREG_SPLIT_NO_EMPTY);
        if (count($t) !== 3) {
            continue;
        }
        $c = versCelsius((float) $t[0], $t[1]);
        $r = $c === null ? null : depuisCelsius($c, $t[2]);
        echo $r === null ? "Erreur : unité inconnue\\n" : sprintf("%.2f %s\\n", $r, $t[2]);
    }
'''
PY['temp-table'] = '''
    import sys
''' + CONV_PY + '''
    def convertir(v, de, vers):
        c = vers_celsius(v, de)
        r = None if c is None else depuis_celsius(c, vers)
        if r is None:
            raise ValueError("unité inconnue")
        if c < -273.15 - 1e-9:
            raise ValueError("sous le zéro absolu")
        return r

    for ligne in sys.stdin.read().splitlines():
        t = ligne.split()
        try:
            if len(t) == 6 and t[0] == "table":
                debut, fin, pas = int(t[3]), int(t[4]), int(t[5])
                v = debut
                while v <= fin:
                    try:
                        print(f"{v} {t[1]} = {convertir(v, t[1], t[2]):.2f} {t[2]}")
                    except ValueError as e:
                        print(f"Erreur : {e}")
                    v += pas
            elif len(t) == 3:
                print(f"{convertir(float(t[0]), t[1], t[2]):.2f} {t[2]}")
        except ValueError as e:
            print(f"Erreur : {e}")
'''
PHP['temp-table'] = '''
    <?php
''' + CONV_PHP + '''
    function convertir(float $v, string $de, string $vers): float
    {
        $c = versCelsius($v, $de);
        $r = $c === null ? null : depuisCelsius($c, $vers);
        if ($r === null) {
            throw new Exception('unité inconnue');
        }
        if ($c < -273.15 - 1e-9) {
            throw new Exception('sous le zéro absolu');
        }
        return $r;
    }

    while (($ligne = fgets(STDIN)) !== false) {
        $t = preg_split('/\\s+/', trim($ligne), -1, PREG_SPLIT_NO_EMPTY);
        if (count($t) === 6 && $t[0] === 'table') {
            for ($v = (int) $t[3]; $v <= (int) $t[4]; $v += (int) $t[5]) {
                try {
                    printf("%d %s = %.2f %s\\n", $v, $t[1], convertir($v, $t[1], $t[2]), $t[2]);
                } catch (Exception $e) {
                    echo "Erreur : ", $e->getMessage(), "\\n";
                }
            }
        } elseif (count($t) === 3) {
            try {
                printf("%.2f %s\\n", convertir((float) $t[0], $t[1], $t[2]), $t[2]);
            } catch (Exception $e) {
                echo "Erreur : ", $e->getMessage(), "\\n";
            }
        }
    }
'''

# ------------------------------------------------------------------ Nombres aléatoires
LCG_PY = '''
    class Lcg:
        def __init__(self, graine):
            self.x = graine

        def suivant(self):
            self.x = (1103515245 * self.x + 12345) % (1 << 31)
            return self.x

        def entre(self, mn, mx):
            return mn + self.suivant() % (mx - mn + 1)
'''
LCG_PHP = '''
    final class Lcg
    {
        public function __construct(private int $x) {}

        public function suivant(): int
        {
            $this->x = (1103515245 * $this->x + 12345) % (1 << 31);
            return $this->x;
        }

        public function entre(int $min, int $max): int
        {
            return $min + $this->suivant() % ($max - $min + 1);
        }
    }
'''
PY['alea-lcg'] = '''
    import sys
''' + LCG_PY + '''
    for ligne in sys.stdin.read().splitlines():
        t = [int(x) for x in ligne.split()]
        if len(t) != 4:
            continue
        g = Lcg(t[0])
        print(" ".join(str(g.entre(t[2], t[3])) for _ in range(t[1])))
'''
PHP['alea-lcg'] = '''
    <?php
''' + LCG_PHP + '''
    while (($ligne = fgets(STDIN)) !== false) {
        $t = array_map('intval', preg_split('/\\s+/', trim($ligne), -1, PREG_SPLIT_NO_EMPTY));
        if (count($t) !== 4) {
            continue;
        }
        $g = new Lcg($t[0]);
        $v = [];
        for ($i = 0; $i < $t[1]; $i++) {
            $v[] = $g->entre($t[2], $t[3]);
        }
        echo implode(' ', $v), "\\n";
    }
'''
PY['alea-des'] = '''
    import sys
''' + LCG_PY + '''
    for ligne in sys.stdin.read().splitlines():
        t = [int(x) for x in ligne.split()]
        if len(t) != 2:
            continue
        g = Lcg(t[0])
        compte = [0] * 7
        somme = 0
        for _ in range(t[1]):
            f = g.entre(1, 6)
            compte[f] += 1
            somme += f
        meilleur = 1
        for f in range(1, 7):
            print(f"{f} : {'#' * compte[f]} ({compte[f]})")
            if compte[f] > compte[meilleur]:
                meilleur = f
        print(f"moyenne : {somme / t[1]:.2f}")
        print(f"plus fréquent : {meilleur}")
'''
PHP['alea-des'] = '''
    <?php
''' + LCG_PHP + '''
    while (($ligne = fgets(STDIN)) !== false) {
        $t = array_map('intval', preg_split('/\\s+/', trim($ligne), -1, PREG_SPLIT_NO_EMPTY));
        if (count($t) !== 2) {
            continue;
        }
        $g = new Lcg($t[0]);
        $compte = array_fill(0, 7, 0);
        $somme = 0;
        for ($i = 0; $i < $t[1]; $i++) {
            $f = $g->entre(1, 6);
            $compte[$f]++;
            $somme += $f;
        }
        $meilleur = 1;
        for ($f = 1; $f <= 6; $f++) {
            echo "$f : ", str_repeat('#', $compte[$f]), " ({$compte[$f]})\\n";
            if ($compte[$f] > $compte[$meilleur]) {
                $meilleur = $f;
            }
        }
        printf("moyenne : %.2f\\n", $somme / $t[1]);
        echo "plus fréquent : $meilleur\\n";
    }
'''

# ------------------------------------------------------------------ Nombre mystère
PY['mystere-base'] = '''
    import sys

    lignes = sys.stdin.read().splitlines()
    secret = int(lignes[0])
    essais = 0
    for l in lignes[1:]:
        try:
            p = int(l.strip())
        except ValueError:
            continue
        essais += 1
        if p < secret:
            print("C'est plus !")
        elif p > secret:
            print("C'est moins !")
        else:
            print(f"Bravo ! Trouvé en {essais} essai(s).")
            sys.exit()
    print(f"Perdu ! Le nombre était {secret}.")
'''
PHP['mystere-base'] = '''
    <?php
    $secret = (int) trim(fgets(STDIN));
    $essais = 0;
    while (($l = fgets(STDIN)) !== false) {
        $l = trim($l);
        if (!preg_match('/^-?\\d+$/', $l)) {
            continue;
        }
        $p = (int) $l;
        $essais++;
        if ($p < $secret) {
            echo "C'est plus !\\n";
        } elseif ($p > $secret) {
            echo "C'est moins !\\n";
        } else {
            echo "Bravo ! Trouvé en $essais essai(s).\\n";
            exit;
        }
    }
    echo "Perdu ! Le nombre était $secret.\\n";
'''
PY['mystere-complet'] = '''
    import sys

    lignes = sys.stdin.read().splitlines()
    graine = int(lignes[0].strip())
    secret = (1103515245 * graine + 12345) % (1 << 31) % 100 + 1
    essais = 0
    for l in lignes[1:]:
        try:
            p = int(l.strip())
        except ValueError:
            print("Entrée invalide")
            continue
        if not 1 <= p <= 100:
            print("Hors limites")
            continue
        essais += 1
        if p == secret:
            print(f"Bravo ! Trouvé en {essais} essai(s).")
            print(f"Score : {(8 - essais) * 10}")
            sys.exit()
        print("C'est plus !" if p < secret else "C'est moins !")
        if essais == 7:
            print(f"Perdu ! Le nombre était {secret}.")
            sys.exit()
    print("Partie abandonnée.")
'''
PHP['mystere-complet'] = '''
    <?php
    $graine = (int) trim(fgets(STDIN));
    $secret = ((1103515245 * $graine + 12345) % (1 << 31)) % 100 + 1;
    $essais = 0;
    while (($l = fgets(STDIN)) !== false) {
        $l = trim($l);
        if (!preg_match('/^-?\\d+$/', $l)) {
            echo "Entrée invalide\\n";
            continue;
        }
        $p = (int) $l;
        if ($p < 1 || $p > 100) {
            echo "Hors limites\\n";
            continue;
        }
        $essais++;
        if ($p === $secret) {
            echo "Bravo ! Trouvé en $essais essai(s).\\n";
            echo "Score : ", (8 - $essais) * 10, "\\n";
            exit;
        }
        echo $p < $secret ? "C'est plus !\\n" : "C'est moins !\\n";
        if ($essais === 7) {
            echo "Perdu ! Le nombre était $secret.\\n";
            exit;
        }
    }
    echo "Partie abandonnée.\\n";
'''

# ------------------------------------------------------------------ Tâches
PY['taches-base'] = '''
    import sys

    taches = []          # listes [id, texte, faite]
    prochain = 1
    for ligne in sys.stdin.read().splitlines():
        cmd, _, reste = ligne.partition(" ")
        if cmd == "ajouter":
            taches.append([prochain, reste, False])
            print(f"Tâche {prochain} ajoutée")
            prochain += 1
        elif cmd == "liste":
            if not taches:
                print("Aucune tâche")
            for id_, texte, faite in taches:
                print(f"[{'x' if faite else ' '}] {id_}. {texte}")
        elif cmd == "fait":
            id_ = int(reste) if reste.strip().isdigit() else 0
            t = next((t for t in taches if t[0] == id_), None)
            if t:
                t[2] = True
                print(f"Tâche {id_} terminée")
            else:
                print("Tâche introuvable")
'''
PHP['taches-base'] = '''
    <?php
    $taches = [];   // id => ['texte' => …, 'faite' => …]
    $prochain = 1;
    while (($ligne = fgets(STDIN)) !== false) {
        $ligne = rtrim($ligne, "\\r\\n");
        [$cmd, $reste] = array_pad(explode(' ', $ligne, 2), 2, '');
        switch ($cmd) {
            case 'ajouter':
                $taches[$prochain] = ['texte' => $reste, 'faite' => false];
                echo "Tâche $prochain ajoutée\\n";
                $prochain++;
                break;
            case 'liste':
                if (!$taches) {
                    echo "Aucune tâche\\n";
                }
                foreach ($taches as $id => $t) {
                    echo '[', $t['faite'] ? 'x' : ' ', "] $id. {$t['texte']}\\n";
                }
                break;
            case 'fait':
                $id = (int) trim($reste);
                if (isset($taches[$id])) {
                    $taches[$id]['faite'] = true;
                    echo "Tâche $id terminée\\n";
                } else {
                    echo "Tâche introuvable\\n";
                }
                break;
        }
    }
'''
PY['taches-priorites'] = '''
    import sys

    NOMS = ["haute", "normale", "basse"]
    taches = {}          # id -> [texte, priorité, faite]
    prochain = 1
    for ligne in sys.stdin.read().splitlines():
        cmd, _, reste = ligne.partition(" ")
        id_ = int(reste) if reste.strip().isdigit() else 0
        if cmd == "ajouter":
            prio, texte = 1, reste
            premier, _, suite = reste.partition(" ")
            if premier == "!haute" and suite:
                prio, texte = 0, suite
            elif premier == "!basse" and suite:
                prio, texte = 2, suite
            taches[prochain] = [texte, prio, False]
            print(f"Tâche {prochain} ajoutée")
            prochain += 1
        elif cmd == "liste":
            if not taches:
                print("Aucune tâche")
            for i, (texte, prio, faite) in sorted(taches.items(), key=lambda kv: (kv[1][1], kv[0])):
                print(f"[{'x' if faite else ' '}] {i}. ({NOMS[prio]}) {texte}")
        elif cmd == "fait":
            if id_ in taches:
                taches[id_][2] = True
                print(f"Tâche {id_} terminée")
            else:
                print("Tâche introuvable")
        elif cmd == "supprimer":
            if taches.pop(id_, None) is not None:
                print(f"Tâche {id_} supprimée")
            else:
                print("Tâche introuvable")
        elif cmd == "stats":
            print(f"{sum(1 for t in taches.values() if t[2])}/{len(taches)} terminée(s)")
'''
PHP['taches-priorites'] = '''
    <?php
    const NOMS = ['haute', 'normale', 'basse'];
    $taches = [];
    $prochain = 1;
    while (($ligne = fgets(STDIN)) !== false) {
        $ligne = rtrim($ligne, "\\r\\n");
        [$cmd, $reste] = array_pad(explode(' ', $ligne, 2), 2, '');
        $id = (int) trim($reste);
        switch ($cmd) {
            case 'ajouter':
                [$premier, $suite] = array_pad(explode(' ', $reste, 2), 2, '');
                $prio = 1;
                $texte = $reste;
                if ($premier === '!haute' && $suite !== '') {
                    [$prio, $texte] = [0, $suite];
                } elseif ($premier === '!basse' && $suite !== '') {
                    [$prio, $texte] = [2, $suite];
                }
                $taches[$prochain] = ['texte' => $texte, 'prio' => $prio, 'faite' => false];
                echo "Tâche $prochain ajoutée\\n";
                $prochain++;
                break;
            case 'liste':
                if (!$taches) {
                    echo "Aucune tâche\\n";
                }
                $ids = array_keys($taches);
                usort($ids, fn($a, $b) => [$taches[$a]['prio'], $a] <=> [$taches[$b]['prio'], $b]);
                foreach ($ids as $i) {
                    $t = $taches[$i];
                    echo '[', $t['faite'] ? 'x' : ' ', "] $i. (", NOMS[$t['prio']], ") {$t['texte']}\\n";
                }
                break;
            case 'fait':
                if (isset($taches[$id])) {
                    $taches[$id]['faite'] = true;
                    echo "Tâche $id terminée\\n";
                } else {
                    echo "Tâche introuvable\\n";
                }
                break;
            case 'supprimer':
                if (isset($taches[$id])) {
                    unset($taches[$id]);
                    echo "Tâche $id supprimée\\n";
                } else {
                    echo "Tâche introuvable\\n";
                }
                break;
            case 'stats':
                $faites = count(array_filter($taches, fn($t) => $t['faite']));
                echo "$faites/", count($taches), " terminée(s)\\n";
                break;
        }
    }
'''


def ajouter(path):
    projets = yaml.safe_load(open(path, encoding='utf-8'))
    for p in projets:
        for l in ('python', 'php'):
            if l not in p['languages']:
                p['languages'].append(l)
        for s in p['steps']:
            s['starters'] = {**s['starters'], 'python': STARTER_PY, 'php': STARTER_PHP}
            s['solutions'] = {**s['solutions'], 'python': code(PY[s['id']]), 'php': code(PHP[s['id']])}
    with open(path, 'w', encoding='utf-8') as f:
        f.write('# Projets — niveau débutant\n# Chaque étape a un énoncé, des tests (dont cachés) et une solution par langage.\n')
        yaml.dump(projets, f, Dumper=yaml.SafeDumper, allow_unicode=True, sort_keys=False, width=1000)


if __name__ == '__main__':
    ajouter(sys.argv[1])
    print('Python et PHP ajoutés :', sys.argv[1])
