# Tâches du projet A : qui fait quoi

> Écrit le 2026-12-27, revu le 2026-12-28 après la relecture de Yousra. **À compléter par le groupe : la colonne « Qui ».**
>
> Chaque membre travaille sur sa partie avec sa propre session Claude Code, qui sert d'orchestrateur. Les règles de l'orchestrateur sont dans `CLAUDE.md`, les sous-agents dans `.claude/agents/`.

## 1. L'architecture en bref

```
 Humain : « Fais le ticket T-0x »
    │
    ▼
 Orchestrateur : la session Claude Code (claude-opus-5-5)
    │   lit le ticket, le contrat et les tests ; ne code pas lui-même
    ▼
 codeur (claude-sonnet-5-5)       écrit le code du ticket, lance les tests,
    │                             corrige 3 fois au maximum
    ▼
 Orchestrateur                    relance les tests lui-même, vérifie
    │                             que tests/ n'a pas bougé
    ▼
 relecteur (claude-opus-5-5)      lit seulement : compare au contrat,
    │                             cherche les défauts que les tests ne voient pas
    │   défaut bloquant → retour au codeur, une seule fois
    ▼
 Humain : relit, commite (trailers IA: et Run:), ouvre la PR
```

**Les garde-fous** (revus le 2026-12-28, après la relecture de Yousra) :
- Une règle de `.claude/settings.json` empêche les outils d'édition de toucher `tests/projet_a/`. Elle part du dossier où Claude Code est ouvert : il faut donc l'ouvrir **à la racine du dépôt**, et l'orchestrateur le vérifie. Testé : une modification d'un fichier de tests est refusée. La règle ne couvre pas les commandes shell : l'orchestrateur vérifie donc aussi que `git status tests/` est vide.
- Les tests se lancent par un seul script, `tools/run-tests.sh`, qui n'accepte qu'un nom de fichier `test_*.py`. C'est la seule commande autorisée sans demande de permission. Une règle empêche les outils d'édition des agents de modifier ce script (testé). Comme pour les tests, elle ne couvre pas les commandes shell : l'orchestrateur vérifie donc aussi que `git status tools/run-tests.sh` est vide (PR #6 de Yousra). Le conteneur monte `tests/` en lecture seule. Avant, la règle autorisait la longue commande Docker suivie d'un `*` : on pouvait y glisser n'importe quelle commande.
- Les sous-agents démarrent sans les fichiers CLAUDE.md (`omitClaudeMd: true`, Claude Code 2.1.271 minimum). Testé : le codeur ne voit pas CLAUDE.md, et il tourne bien sur `claude-sonnet-5-5`. Deux limites :
  - il peut encore ouvrir le fichier avec son outil de lecture : le réglage retire CLAUDE.md du contexte de départ, il n'en interdit pas la lecture ;
  - Claude Code lui recopie aussi les derniers messages de l'humain à l'orchestrateur, l'état Git, la date et l'environnement. Constaté dans l'historique du sous-agent ; la doc officielle ne parle pas des messages recopiés.

  Le « contexte contrôlé » de l'architecture veut donc dire : pas de CLAUDE.md au départ, seulement l'entrée donnée par l'orchestrateur et ces quelques informations.
- Le relecteur n'a aucun outil d'écriture.
- Aucun agent ne commite, ne pousse ou n'installe de logiciel.

### Pourquoi cette architecture

| Façon de faire | Ce qu'elle apporte | Ce qu'elle coûte |
| :--- | :--- | :--- |
| **A.** Les 4 sous-agents de la v0.3 dès maintenant (planificateur, testeur, codeur, relecteur) | Des rôles très séparés | Plus de tokens et de temps par ticket. Le testeur n'a presque plus de rôle : les 60 tests communs existent déjà. Le découpage d'un ticket peut être fait par l'orchestrateur |
| **B. Choisie :** orchestrateur + codeur + relecteur. Le testeur et le planificateur ne seront ajoutés que si une mesure montre qu'ils apportent quelque chose | C'est l'ordre déjà prévu par l'architecture (section 10). Moins de tokens, une mesure plus simple, une relecture indépendante | Moins de rôles à présenter tant qu'aucune mesure ne justifie les deux autres |
| **C.** Une seule session, sans sous-agent | Le moins cher | Pas de relecture indépendante : en phase 1, un code passait 9 tests sur 9 avec 5 défauts. Et pas d'architecture agentique à présenter |

**Le choix des modèles est un point de départ, à confirmer par la mesure :**
- **Codeur sur Sonnet 5.5.** Un modèle plus petit et moins cher suffit peut-être quand la tâche est bien cadrée par des tests (*FrugalGPT*, Chen et al., 2023).
- **Relecteur sur Opus 5.5.** Il tourne sur un autre modèle que le codeur, pour ne pas relire « son propre » travail, et il doit trouver ce que les tests ne voient pas.
- Les modèles sont fixés par leur identifiant exact : les raccourcis `opus` et `sonnet` donnent aujourd'hui les versions 5.6.

## 2. Comment travailler, pour chaque membre

1. Récupérer la dernière version : `git switch main`, puis `git pull`.
2. Créer sa branche pour le ticket : `git switch -c <prenom>_T-0x`.
3. Lancer Docker Desktop, puis `docker compose up -d`.
4. Ouvrir une **nouvelle** session Claude Code **à la racine du dépôt** (version 2.1.271 ou plus récente : `claude --version`), taper `/model claude-opus-5-5`, puis écrire : « Fais le ticket T-0x ».
5. Répondre aux questions de l'orchestrateur (prénom, estimation du temps). Ne pas lui coller d'autre texte : Claude Code recopie les derniers messages de l'humain aux sous-agents. Le laisser travailler. Relire son compte rendu et le diff.
6. Commiter soi-même, avec les trailers `IA: genere` et `Run: <id de la session>`. Pousser la branche, ouvrir la PR. Un camarade relit et fusionne.

**Travailler à plusieurs sans se gêner :**
- 1 ticket = 1 branche = 1 PR.
- Chaque ticket ne touche que ses fichiers (colonne « Fichiers autorisés ») : pas de conflit Git entre les tickets.
- Après la fusion de T-00, chacun fait `git pull` sur `main` avant de créer sa branche.
- `journal/taches.csv` : chacun ajoute sa ligne à la fin. Si Git signale un conflit sur ce fichier, on garde les deux lignes.
- Un test qui échoue parce qu'un autre ticket n'est pas encore fusionné ne compte pas comme un échec du codeur. On le note dans la colonne `commentaire`, et on relance après la fusion.

## 3. Les tickets de code

Les tests de chaque ticket créent leurs données directement dans la base : les tickets sont presque indépendants. Les 12 tests de `test_access.py` (jeton absent, rôle insuffisant) passeront peu à peu, chacun avec la partie qu'il touche.

| Ticket | Partie | Routes | Fichiers autorisés | Tests | Dépend de | Qui |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **T-00** | Base commune du projet A | aucune | `backend/projet_a/` (voir ci-dessous) et les lignes `include_router` de `backend/main.py` | aucun test propre : T-01 le vérifie | rien, **à faire en premier** | El Mehdi (fait, PR #8) |
| **T-00b** | Erreurs dans la doc `/docs` | aucune | `backend/projet_a/errors.py` | aucun test : vérifier `/docs` | T-00 (voir les conseils plus bas) | |
| **T-01** | Départements | `GET` `POST` `/departments`, `GET` `PUT` `/departments/{id}` | `backend/projet_a/departments.py` | `test_departments.py` (5, dont `test_crud_admin`, qui attend T-01b) | T-00 | |
| **T-02** | Enseignants | `GET /teachers`, `GET` `PUT` `/teachers/{user_id}/profile`, `GET /teachers/{user_id}/service` | `backend/projet_a/teachers.py` | `test_teachers.py` (8) | T-00. Le test `test_bilan_de_service_hetd` a besoin de `POST /assignments` (T-04) | |
| **T-03** | Vœux | `GET` `POST` `/wishes`, `PUT` `DELETE` `/wishes/{id}` | `backend/projet_a/wishes.py` | `test_wishes.py` (9, dont 2 qui attendent T-03b) | T-00 | |
| **T-04** | Affectations | `GET` `POST` `/assignments`, `PUT` `DELETE` `/assignments/{id}`, `POST /assignments/validate` | `backend/projet_a/assignments.py` | `test_assignments.py` (14, dont `test_devalidation_par_admin`, qui attend T-04b) | T-00. **Commencer par `POST /assignments`** : T-02, T-05 et T-06 en ont besoin | Yousra (fait, PR #11) |
| **T-05** | Couverture | `GET /subjects/{id}/coverage` | `backend/projet_a/coverage.py` | `test_coverage.py` (5, dont `test_couverture_annuelle_only_uncovered`, qui attend T-05b) | T-00. Deux tests ont besoin de `POST /assignments` (T-04) | |
| **T-06** | Génération et historique | `POST /assignments/generate`, `GET /assignments/runs`, `GET /assignments/runs/{id}` | `backend/projet_a/generation.py` et `backend/projet_a/algorithmes/` | `test_generate.py` (7) | T-04, la conception de l'algorithme (T-ALGO) et **l'accord du groupe 1** sur ses 3 routes et sur le nom de la route (H-006) | |

**Un ordre possible à 5 :** une personne fait T-00 puis T-01, pour donner l'exemple aux autres. Dès que T-00 est fusionné, les quatre autres prennent T-02, T-03, T-04 et T-05 en parallèle. T-06 vient à la fin.

### Les routes en attente de l'accord du groupe 1

Votre règle (architecture, section 1) : une route n'est codée qu'une fois validée avec le groupe 1. Ces 7 opérations ne figurent pas dans le document commun `Plan_Projet_M2` (CHANGELOG, H-006). Elles sont donc sorties des tickets principaux.

- **En attendant l'accord**, les tests listés ci-dessous restent en échec. Ce n'est pas un échec du codeur : on le note dans la colonne `commentaire`.
- **Après l'accord**, noté dans le CHANGELOG, chaque route devient un petit ticket à part, avec sa propre PR.
- **Si le groupe 1 refuse une route**, on la retire du contrat, et les tests concernés sont à revoir avec lui : ce sont des tests communs.

| Ticket | Route | Tests qui l'attendent | Qui |
| :--- | :--- | :--- | :--- |
| **T-01b** | `DELETE /departments/{id}` | `test_crud_admin` (`test_departments.py`) | |
| **T-03b** | `PUT /wishes/{id}/status` (accepter ou refuser un vœu) | `test_cycle_accepte_puis_verrouille`, `test_statut_invalide_422` (`test_wishes.py`) | |
| **T-04b** | `POST /assignments/unvalidate` (annuler la validation d'une année) | `test_devalidation_par_admin` (`test_assignments.py`) et un cas de `test_access.py` | |
| **T-05b** | `GET /coverage` (couverture de toutes les UE d'une année) | `test_couverture_annuelle_only_uncovered` (`test_coverage.py`) | |
| **T-06** | `POST /assignments/generate`, `GET /assignments/runs`, `GET /assignments/runs/{id}` | les 7 tests de `test_generate.py` et deux cas de `test_access.py` | voir le tableau du dessus |

### Ce que T-00 doit produire

Les autres tickets s'appuient dessus. Il faut donc s'y tenir.

- **`backend/projet_a/errors.py`**
  - `ApiError(status: int, code: str, message: str, details: dict | None = None)` : l'exception que les routes du projet A lèvent pour une erreur métier, par exemple `ApiError(409, "VOLUME_EXCEEDED", "…")`.
  - `new_router(**kwargs) -> APIRouter` : un routeur dont **toutes** les erreurs sortent au format `{code, message, details}` du contrat. Codes génériques : 401 `UNAUTHORIZED`, 403 `FORBIDDEN`, 404 `NOT_FOUND`, 409 `ALREADY_EXISTS` (contrainte d'unicité), 409 `IN_USE` (élément encore utilisé ailleurs), 422 `VALIDATION_ERROR`.
  - **Comment** (piège relevé par Yousra le 2026-12-28) : `backend/main.py` et `backend/security.py` renvoient leurs erreurs au format `{"detail": ...}`. FastAPI ne permet pas un traitement d'erreurs propre à un seul routeur, et changer celui de l'application toucherait les routes du dépôt commun (interdit). `new_router()` crée donc un `APIRouter(route_class=...)` avec une classe de route à nous, qui attrape elle-même les erreurs et les convertit :
    - `ApiError` → son code ;
    - `HTTPException` → le code générique de son statut HTTP (les 401 et 403 viennent de `get_current_user` et `require_roles`) ;
    - `RequestValidationError` → 422 `VALIDATION_ERROR` ;
    - les erreurs PostgreSQL (psycopg) : `UniqueViolation` → 409 `ALREADY_EXISTS` ; `ForeignKeyViolation` → 409 `IN_USE` ou 422 `VALIDATION_ERROR`, avec la même règle que `backend/main.py` ; `CheckViolation` → 422 `VALIDATION_ERROR`.
  - Les routes du dépôt commun (`/auth`, `/users`…) gardent leur format actuel.
- **Un fichier par partie**, chacun avec `router = new_router(tags=[...])` et encore aucune route : `departments.py`, `teachers.py`, `wishes.py`, `assignments.py`, `coverage.py`, `generation.py`, plus `__init__.py`.
- **`backend/main.py`** : seulement les 6 lignes `app.include_router(...)` qui branchent ces routeurs, et la ligne d'import qui va avec.
- **Les rôles** : on réutilise `require_roles(...)` de `backend/security.py`. La règle « TEACHER (soi) » est vérifiée dans chaque route.
- Les codes génériques ci-dessus ne sont pas encore dans le contrat : il faudra les y ajouter, en passant par le CHANGELOG.

### Conseils pour T-01 à T-06 (relecture de T-00, 2026-12-28)

T-00 est fait (PR #8). Son relecteur a relevé des pièges pour la suite. Les règles générales sont aussi dans la fiche du codeur (`.claude/agents/codeur.md`).

- **Erreurs :** toujours `ApiError(status, code, message, details)`, jamais `HTTPException`. Sinon, un 409 sort avec le code de repli `ERROR`, qui n'est pas dans le contrat, et un 404 avec le message anglais `Not Found`.
- **Routes :** seulement avec `@router.<méthode>`, sur le `router` du fichier. Une route d'un autre routeur garderait l'ancien format `{"detail"}`.
- **Champs :** bornés dans Pydantic (`max_length` du contrat, plafond sur les heures). Seules 3 erreurs PostgreSQL sont converties : une valeur trop longue ou trop grande donnerait une erreur 500.
- **T-04 :** vérifier soi-même que le volume existe, et lever `ApiError(404, "NOT_FOUND", …)`. `test_assignments.py` attend un 404 pour un volume inconnu, alors que la clé étrangère seule donnerait un 422.
- **T-00b :** `new_router` ne déclare pas encore le schéma `Error` du contrat pour les réponses d'erreur. La doc `/docs` annonce donc encore l'ancien format 422 `{"detail": [...]}`. On le corrige une seule fois, dans `errors.py` : aucun ticket ne doit le faire de son côté.
- **Contrat :** les codes génériques (`UNAUTHORIZED`, `FORBIDDEN`, `NOT_FOUND`, `IN_USE`, `VALIDATION_ERROR`, et le repli `ERROR`) sont à faire valider par le groupe 1, puis à ajouter au contrat en passant par le CHANGELOG (tâche T-GROUPE1).

## 4. Les tâches sans code de l'application

| Tâche | Contenu | Pourquoi | Qui |
| :--- | :--- | :--- | :--- |
| **T-MESURE** | Script qui lit les transcripts d'un run : la session principale, et les sous-agents dans `~/.claude/projects/<projet>/<session>/subagents/agent-<id>.jsonl`. Il compte chaque réponse une seule fois (`message.id`) et remplit les tokens, le coût et la durée de `journal/taches.csv`. Ensuite, `journal/stats.py` | Sans lui, les colonnes de tokens restent vides. **Urgent :** Claude Code efface les transcripts au bout de 30 jours par défaut | Yousra |
| **T-ALGO** | Concevoir l'algorithme de répartition sur papier : un glouton d'abord, puis une amélioration. Noter la complexité, les limites, les alternatives | Le cadrage l'exige du groupe (« absolument pas » exempté). À faire avant T-06 | |
| **T-GROUPE1** | Faire valider par le groupe 1 les 7 opérations en attente, le nom de la route de génération (H-006 du CHANGELOG) et les codes d'erreur génériques de T-00 | Sans accord, ces routes ne doivent pas être codées | |
| **T-CI** | GitHub Actions : lancer les 60 tests à chaque PR | Demandé par le Plan du projet | |
| **T-ETAT-ART** | État de l'art des architectures agentiques, avec des sources | Attendu du groupe agentique par le cadrage | |
| **T-RELECTURE** | Évaluer le code du groupe 1 | Demandé par le cadrage (« évaluer le code des autres ») | |
| **T-JOURNAL** | Compléter les « à compléter » de `docs/journal.md` (surtout les durées) | Le journal sert au rapport | |
