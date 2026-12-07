# Mettre Codemori sur un nom de domaine en HTTPS (OVH + TrueNAS + Nginx Proxy Manager)

Objectif : `https://codemori.mon-scolaire.fr` → ta box → TrueNAS → Nginx Proxy Manager (NPM) → Codemori, avec un certificat Let's Encrypt renouvelé automatiquement, sans toucher au système de TrueNAS.

```
Visiteur ──HTTPS 443──► Box (82.67.147.236) ──► TrueNAS : NPM (conteneur) ──HTTP──► Codemori (port 30480)
```

> On ne modifie **rien** dans le système de base de TrueNAS : NPM est une application (conteneur Docker) du catalogue, avec ses données dans un dataset. Pas d'`apt`, pas de fichier système.

---

## Étape 0 — Relever les informations

Dans le **Shell** de TrueNAS (*System → Shell*) :

```bash
# 1. Adresse IP locale du NAS (ligne « inet » de l'interface principale, ex. 192.168.1.52)
ip -4 addr show | grep inet

# 2. Ports déjà utilisés sur le NAS
sudo ss -lntp | grep -E ':(80|443|81|30020|30021|30022|30480|8930)\b'

# 3. Codemori répond-il sur le réseau local ?
curl -sI http://127.0.0.1:30480 | head -1     # attendu : HTTP/1.1 200 OK
```

Note :

| Information | Où la trouver | Exemple |
|---|---|---|
| IP locale du NAS | commande 1 | `192.168.1.52` |
| Port de Codemori sur le NAS | ton YAML, ligne `ports: - "30480:4000"` | `30480` |
| Port 8930 | règle de redirection de ta box (8930 → NAS:30480) | à supprimer à la fin |

En général, **l'interface web de TrueNAS occupe déjà les ports 80 et 443** du NAS (commande 2). Ce n'est pas un problème : on ne les lui prend pas (voir étape 3).

---

## Étape 1 — DNS chez OVH

*Espace client OVH → Web Cloud → Noms de domaine → mon-scolaire.fr → Zone DNS → Ajouter une entrée* :

| Type | Sous-domaine | Cible | TTL |
|---|---|---|---|
| **A** | `codemori` | `82.67.147.236` | par défaut |

- S'il existe déjà une entrée `codemori` (A, AAAA ou CNAME), supprime-la ou modifie-la.
- **Pas d'enregistrement AAAA** (IPv6) sauf si tu sais que ton NAS est joignable en IPv6 : sinon les visiteurs en IPv6 tomberaient dans le vide.
- Vérifie (depuis n'importe quel PC, après quelques minutes) : `nslookup codemori.mon-scolaire.fr` → doit répondre `82.67.147.236`.

> Ton adresse IP publique doit être **fixe**. Chez Free c'est le cas en IPv4 (en dehors du mode « IP partagée » : si ta Freebox est en IP partagée, demande une IP fullstack dans ton espace abonné Free, c'est gratuit).

---

## Étape 2 — Installer Nginx Proxy Manager (application TrueNAS)

1. *Apps → Discover Apps* → cherche **Nginx Proxy Manager** → *Install*.
2. Réglages :
   - **Network → HTTP Port** : garde le port proposé (par ex. `30021`) — *ne mets pas 80*, il est déjà pris par TrueNAS.
   - **Network → HTTPS Port** : garde le port proposé (par ex. `30022`) — *ne mets pas 443*.
   - **Network → Web UI Port** : port proposé (par ex. `30020`), pour l'interface d'administration de NPM.
   - **Storage** : pour les données (`/data`) et les certificats (`/etc/letsencrypt`), choisis des **Host Path** dans un dataset dédié, par ex. `/mnt/tank/apps/npm/data` et `/mnt/tank/apps/npm/letsencrypt` (crée-les avant dans *Datasets*). Ainsi la config et les certificats survivent aux mises à jour et réinstallations.
3. *Install*, puis attends l'état **Running**.
4. Ouvre `http://IP-DU-NAS:30020`, connecte-toi (au premier lancement, NPM demande de créer le compte administrateur ; sur les anciennes versions : `admin@example.com` / `changeme`) et **change immédiatement** l'e-mail et le mot de passe.

> Note bien les deux ports choisis (HTTP et HTTPS) : on s'en sert à l'étape 3.

---

## Étape 3 — Redirections de ports sur la box

Sur la **Freebox** : *Freebox OS (mafreebox.freebox.fr) → Paramètres de la Freebox → Gestion des ports → Ajouter une redirection* :

| Port externe | Protocole | IP de destination | Port de destination |
|---|---|---|---|
| **80** | TCP | IP du NAS (ex. 192.168.1.52) | port HTTP de NPM (ex. 30021) |
| **443** | TCP | IP du NAS | port HTTPS de NPM (ex. 30022) |

- Le port **80** est nécessaire pour que Let's Encrypt valide le domaine (puis pour rediriger HTTP → HTTPS).
- Si la box refuse le port 80 ou 443 (déjà utilisé), désactive l'« accès à distance » de Freebox OS sur ces ports ou change son port (*Paramètres → Accès à distance*).
- Donne au NAS une **adresse IP fixe** : *Paramètres → DHCP → Baux statiques*, sinon les redirections casseront au prochain changement d'IP.

---

## Étape 4 — Créer le Proxy Host

Dans NPM : *Hosts → Proxy Hosts → Add Proxy Host*.

Onglet **Details** :

| Champ | Valeur |
|---|---|
| Domain Names | `codemori.mon-scolaire.fr` |
| Scheme | `http` |
| Forward Hostname / IP | **IP locale du NAS** (ex. `192.168.1.52`) — pas `localhost` : NPM tourne dans un conteneur |
| Forward Port | **`30480`** (le port de Codemori sur le NAS, pas 8930 qui est le port externe de la box) |
| Cache Assets | désactivé |
| Block Common Exploits | ✅ |
| Websockets Support | ✅ |

Onglet **SSL** :

| Champ | Valeur |
|---|---|
| SSL Certificate | *Request a new SSL Certificate* (Let's Encrypt) |
| Force SSL | ✅ |
| HTTP/2 Support | ✅ |
| HSTS Enabled | ✅ (une fois que tout marche) |
| Email | ton adresse (alertes d'expiration) |
| I Agree to the Let's Encrypt ToS | ✅ |

*Save*. Le certificat est obtenu en quelques secondes et **renouvelé automatiquement** par NPM (tous les ~60 jours).

En cas d'échec du certificat : le DNS ne pointe pas encore vers ta box (attends la propagation), ou le port 80 externe n'arrive pas sur NPM (vérifie l'étape 3).

---

## Étape 5 — Dire à Codemori sa nouvelle adresse

*Apps → codemori → Edit* (YAML), dans `environment` du service `app` :

```yaml
PUBLIC_URL: https://codemori.mon-scolaire.fr
COOKIE_SECURE: "true"
```

*Save*. `PUBLIC_URL` sert aux liens des e-mails (vérification, mot de passe oublié), à la connexion Google/Facebook et aux paiements Stripe. Pense à mettre à jour :

- **Google OAuth** (console.cloud.google.com → Identifiants) : URI de redirection `https://codemori.mon-scolaire.fr/api/auth/oauth/google/callback` ;
- **Facebook** : même chose avec `/facebook/callback` ;
- **Stripe** : URL du webhook `https://codemori.mon-scolaire.fr/api/billing/webhook` ;
- **AdSense** : ajoute le site `mon-scolaire.fr` (le fichier `ads.txt` est servi automatiquement).

---

## Étape 6 — Tester

```bash
nslookup codemori.mon-scolaire.fr                     # → 82.67.147.236
curl -sI http://codemori.mon-scolaire.fr | head -3    # → 301 vers https://
curl -sI https://codemori.mon-scolaire.fr | head -3   # → HTTP/2 200
```

Puis dans un navigateur **depuis la 4G** (hors de ton réseau) : cadenas valide, connexion, exercice exécuté.

> Depuis ton propre réseau, si le domaine ne répond pas alors qu'il marche en 4G, c'est que ta box ne gère pas le « NAT loopback » : utilise l'adresse locale chez toi, ou ajoute `codemori.mon-scolaire.fr` → IP du NAS dans le DNS local de ta box/routeur.

---

## Étape 7 — Fermer l'accès direct (8930)

Une fois le HTTPS validé :

1. Sur la box, **supprime la redirection du port 8930** : plus personne ne peut contourner le reverse proxy depuis Internet.
2. Le port `30480` reste joignable **uniquement sur ton réseau local** (NPM s'en sert) : c'est voulu, il n'est plus exposé sur Internet.
3. Vérifie depuis la 4G : `http://82.67.147.236:8930` ne doit plus répondre.

---

## Récapitulatif sécurité

- Seuls les ports **80 et 443** sont ouverts, et ils arrivent sur NPM, pas sur TrueNAS ni sur Codemori.
- L'interface de TrueNAS et celle de NPM (`30020`) **ne sont jamais** redirigées sur la box. Pour administrer à distance, utilise un VPN (app **WireGuard** ou **Tailscale** du catalogue TrueNAS).
- NPM et ses certificats sont dans un dataset : inclus-le dans tes **instantanés** et ta sauvegarde.
- Mises à jour : *Apps → Nginx Proxy Manager → Update* quand une nouvelle version apparaît.
