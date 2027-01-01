# Journal de bord : groupe 4 (agentique, projet A)

Une entrée par séance de travail. Le journal sert de trace pour le rapport et alimente les métriques : temps passé, usage de l'IA, décisions.

**À noter dans chaque entrée :** la date, qui, la durée, ce qui a été fait, les outils d'IA utilisés et pour quoi, les mesures, les problèmes rencontrés et les décisions prises.

Les décisions importantes vont aussi dans le tableau « Décisions » en bas, avec leur justification.

**La phase 1 (du 2026-11-12 au 2026-12-02)** s'est faite avec un outillage local, arrêté le 2026-12-04. Tout ce qui a été fait, mesuré et appris pendant cette phase est regroupé dans `docs/phase1-bilan.md`, pour le rapport. Les entrées ci-dessous y renvoient.

---

## 2026-11-12 : lecture du cadrage et propositions pour le socle commun

- **Qui :** El Mehdi
- **Durée :** _à compléter_
- **Outils d'IA :** Claude Code, pour l'analyse du projet, les recherches et la rédaction de `CHANGELOG.md` et de `docs/openapi-auth.yaml`.

### Ce qui a été fait

- Lecture du document de cadrage, du Google Doc Plan_Projet_M2 et du repo. Le groupe 4 est le groupe agentique du projet A. Son binôme est probablement le groupe 1, à confirmer.
- Préparation de propositions pour le socle commun, **pas encore envoyées** :
  - `CHANGELOG.md`, avec les propositions H-001 à H-003 ;
  - `docs/openapi-auth.yaml`, avec les 11 routes, vérifiées par un validateur OpenAPI.
- **Phase 1 :** mise en place de l'outillage local, premier benchmark et premier essai de l'agent de code. Voir `docs/phase1-bilan.md`.

### Prochaines étapes

- Contacter le groupe 1 et envoyer les propositions pour le socle commun.

---

## 2026-11-13 : mesures de la phase 1

- **Qui :** El Mehdi
- **Durée :** _à compléter_
- **Outils d'IA :** Claude Code, pour le guide de démo.
- **Phase 1 :** deux exécutions du benchmark, à froid et à chaud. Voir `docs/phase1-bilan.md`, section 4.3.

---

## 2026-11-20 : mise en commun du projet A (branche `yousra`)

- **Qui :** Yousra Jamhour (commit `925c2f3`), avec les référents du groupe 4 : Mhand (data, DE) et Touil (API, DFS).
- **Durée :** environ 1 h 10 de session Claude Code, en trois fois : 30 minutes le 13 novembre, 25 le 19 et 15 le 20 (commit à 11 h 24). Mesuré avec les heures du transcript de la session ; le temps passé hors de la session (lecture, discussion) n'est pas compté.
- **État :** fusionné dans `main` le 2026-12-02 à 10 h 35 par Yousra (PR #1, commit `2c0a709`). Le contenu fusionné est identique au commit `925c2f3`.

### Ce qui a été fait (d'après le commit)

- **`db/projet_a.sql`**, chargé après `init.sql` par `docker-compose.yml`. Il contient :
  - `departments` et `teacher_profiles` ;
  - `teacher_wishes` ;
  - `service_assignments`, avec `group_id`, le cycle DRAFT → VALIDATED et la source MANUAL ou ALGORITHM ;
  - `assignment_runs` ;
  - le coefficient HETD par type de séance ;
  - les vues `v_teacher_service` et `v_subject_coverage`.
- **`docs/openapi-projet-A.yaml`** : le contrat du projet A, avec 17 chemins et 25 opérations.
- **`tests/projet_a/`** : 60 tests d'acceptation écrits avant le code, communs avec le groupe 1.
- **`docs/contrat-api-uml.pdf`** : le contrat et 9 diagrammes UML. Il est généré par `docs/build_contrat_pdf.py`, et le prompt utilisé est dans `docs/prompt-contrat-api-uml.md`.
- **`CHANGELOG.md`** : les propositions H-001 à H-005, toutes au statut PROPOSÉ, et les questions ouvertes à trancher avec le groupe 1.
- **Phase 1 :** l'outillage commun de l'agent de code et l'accès au modèle pour les membres sans carte graphique. Voir `docs/phase1-bilan.md`, section 2.

---

## 2026-12-02 : alignement des documents du groupe 4 sur les décisions communes

- **Qui :** El Mehdi (auteur du commit `b092936`, qui contient cette entrée)
- **Durée :** _à compléter_
- **Outils d'IA :** Claude Code, pour :
  - lire la branche `yousra` et les documents de métriques ;
  - mettre à jour les documents.

### Ce qui a été fait

- **Lecture :**
  - toute la branche `yousra` ;
  - les documents « Mise au propre métriques » : le document commun, celui du groupe 1, et les grilles des groupes 3 et 4.
- **`docs/architecture-agentique.md`, passé en v0.2.** Il reprend :
  - les définitions de la grille : une tâche = une route = un ticket = une PR ;
  - les tests communs ;
  - les sources de mesures et les colonnes de `journal/taches.csv` ;
  - la checklist du relecteur, complétée avec les conventions du contrat du projet A.
- **`docs/openapi-auth.yaml`, passé en v0.2.** Il est aligné sur le résumé H-003 du PDF du contrat :
  - `PUT /users/{user_id}` au lieu de `PATCH` ;
  - `GET /users` et `GET /users/{user_id}` réservés à ADMIN, `GET /roles` à ADMIN et MANAGER ;
  - les erreurs au même format que le projet A (`code`, `message`, `details`) ;
  - un hachage bcrypt compatible avec pgcrypto.
  Contrôle : le YAML se lit, 11 opérations, aucune référence cassée.
- **`journal/taches.csv` créé**, avec seulement l'en-tête : les colonnes exactes de la grille.
- **Ménage :** suppression de l'ancien `CHANGELOG.md` local, remplacé par celui de la branche `yousra`. Le dossier `docs/relectures/` sera créé à la première PR.
- **Phase 1 :** vérification des réglages de l'agent de code. Voir `docs/phase1-bilan.md`, section 4.5.

### Points relevés pour le groupe

- **Le `CHANGELOG.md` local bloquait l'intégration.** C'était la version du 12/11, non suivie par git. Git refuse d'intégrer une branche qui ajoute un fichier déjà présent sans être suivi (testé). Il a été supprimé le 2026-12-02.
- **L'authentification du socle est un prérequis.** Tous les tests du projet A commencent par `POST /auth/login`. Il faut décider qui l'implémente.
- **Il manque la table `refresh_tokens`**, nécessaire au refresh révocable de H-003.
- **Les tests de `tests/projet_a/` se lancent depuis le poste**, pas dans le conteneur. Il faut pytest, httpx et psycopg sur chaque poste, et leur installation demande l'accord du groupe.

### Prochaines étapes

- ~~Intégrer la branche `yousra` par une PR.~~ Fait : voir l'entrée suivante.
- Faire valider H-001 à H-005 : le groupe 1 pour le projet A, les 4 groupes pour le socle.
- Décider qui implémente l'authentification.
- Écrire `journal/stats.py` et brancher la CI (GitHub Actions).

---

## 2026-12-02 (suite) : fusion de la PR #1

- **Qui :** Yousra pour la fusion. El Mehdi pour la récupération (auteur du commit `b092936`, qui contient cette entrée).
- **Durée :** _à compléter_
- **Outils d'IA :** Claude Code, pour contrôler la fusion.

### Ce qui a été fait

- **Contrôle de la fusion.** `git diff 925c2f3 2c0a709` est vide : ce qui a été fusionné est exactement ce qui avait été relu le matin. Les constats de l'entrée précédente restent valables.
- **La branche distante `ysh_dev`** pointe sur l'ancien `main` (`1d9de9b`). Il n'y a rien à y intégrer.

### Reste à faire

- Les points de l'entrée précédente restent ouverts : l'authentification, `refresh_tokens`, les dépendances de test et `stats.py`.

---

## 2026-12-02 (suite) : état de départ des tests

- **Qui :** El Mehdi (auteur du commit `b092936`, qui contient cette entrée). **Outils d'IA :** Claude Code.
- **La base a été recréée** avec `docker compose down -v` puis `up`. Les tables du projet A (`departments`, `teacher_profiles`, `teacher_wishes`, `assignment_runs`, `service_assignments`) et les deux vues sont présentes.
- **Les tests du projet A ont été lancés dans un conteneur jetable.** pytest et httpx y sont installés, rien n'est installé sur le poste :
  ```
  docker compose run --rm --no-deps -v "${PWD}/tests:/tests" -e API_URL=http://backend:8000 -e DATABASE_URL=postgresql://sae:sae@db:5432/sae backend sh -c "pip install -q pytest httpx; python -m pytest /tests/projet_a -q -p no:cacheprovider"
  ```
  **Résultat : 60 échecs sur 60, en 20,8 s**, tous pour la même cause : `POST /auth/login` renvoie 404. C'est l'état de départ attendu, avec les tests écrits avant le code. Ça confirme que le login est le prérequis de toutes les routes du projet A.
- **Phase 1 :** une démo de l'agent de code, avec deux runs de la même consigne. Voir `docs/phase1-bilan.md`, section 4.6.

---

## 2026-12-04 : changement d'outillage, Claude Code orchestre des sous-agents

- **Qui :** El Mehdi, puis Yousra (sur le poste d'El Mehdi). La décision est à valider avec le reste du groupe.
- **Durée :** _à compléter_
- **Outils d'IA :** Claude Code, pour mettre à jour les documents et faire le ménage dans le dépôt.

### La décision

- **L'orchestrateur est Claude Code**, avec l'abonnement Claude Pro. Il pilote des **sous-agents**, un par rôle : planificateur, testeur, codeur, relecteur.
- **Le modèle prévu est Opus 5.5.** Provisoirement, tant que le groupe y a accès, c'est **Fable 5.2** qui est utilisé. Le modèle exact est noté à chaque run.
- **L'outillage local de la phase 1 n'est plus utilisé.**
- **Justification :** _à compléter par le groupe._ Les faits constatés sont dans `docs/phase1-bilan.md`, section 7 : le serveur local ne démarre plus sur le poste de référence, et le modèle local a montré ses limites.

### Ce que ça change

- **Le coût n'est plus de 0 €.** Il y a un abonnement, dont le montant est à noter. On continue de mesurer les tokens et le temps.
- **Le code du projet est envoyé à un service en ligne.** En phase 1, tout restait sur le poste.
- **La source des mesures change.** Vérifié le 2026-12-04 : le transcript de chaque session Claude Code (`~/.claude/projects/<projet>/<session>.jsonl`) enregistre chaque réponse avec l'heure, le modèle et les tokens (entrée, sortie, cache).
- **Les mesures de la phase 1 restent un point de comparaison.** Elles ne sont pas comparables avec les suivantes : ce n'est ni le même modèle ni le même outil.
- **La règle « seul un humain commite » ne change pas.**
- **`docs/architecture-agentique.md` passe en v0.3.** Les rôles, les garde-fous et les mesures sont gardés, et l'outillage est remplacé.

### Ménage dans le dépôt

- **Tout l'outillage de la phase 1 est retiré :** l'agent de code et ses traces, le notebook de secours, le benchmark et ses résultats. La liste et la façon de les retrouver dans l'historique git sont dans `docs/phase1-bilan.md`, section 8.
- **Ce qui a été fait en phase 1 est gardé dans un seul fichier**, `docs/phase1-bilan.md`, pour le rapport. Le journal et l'architecture n'en gardent que des renvois.
- **La consigne de test est gardée** dans `tools/prompts/demo_departments.txt`, pour la relancer avec le nouvel outil.
- **Le schéma de déploiement du contrat est mis à jour.** Dans `docs/build_contrat_pdf.py`, l'outillage de développement est maintenant Claude Code. `docs/contrat-api-uml.html` et `docs/contrat-api-uml.pdf` ont été régénérés avec ce script.

### À confirmer avant de mesurer

- **Avec le prof.** Le cadrage prévoyait un modèle local, sans abonnement payant. Il faut son accord pour ce changement.
- **Avec le reste du groupe 4.** Cette décision remplace des accords pris ensemble pendant la phase 1, et elle retire du dépôt l'outillage correspondant.
- **Avec le groupe 1.** Le PDF du contrat est partagé avec lui : son schéma de déploiement montre maintenant Claude Code, alors que l'accord du prof n'est pas encore donné.
- **Avec les autres groupes.** La grille commune définit un run mesuré comme une session sur le modèle local de référence. La définition est à revoir.

### Prochaines étapes

- Obtenir l'accord du prof et du groupe.
- Créer les sous-agents dans `.claude/agents/`, en commençant par le codeur.
- Écrire le script qui extrait les tokens et les durées des transcripts.
- Relancer la consigne `tools/prompts/demo_departments.txt` avec Claude Code, pour comparer avec la phase 1 (`docs/phase1-bilan.md`, section 4.6).

## 2026-12-04 (suite) : le fork rattrape le dépôt commun, le login existe

- **Qui :** Yousra (sur le poste d'El Mehdi), _à confirmer_.
- **Durée :** _à compléter_
- **Outils d'IA :** Claude Code (Fable 5.2), pour comparer notre dépôt au dépôt commun, faire la fusion et lancer les tests.

### Le constat

- **Le dépôt commun contient déjà l'API du socle.** Elle est dans `ThomasSanna/M2-Academic-Core-SAE` depuis le 2026-11-13 (commit `d0035d1`, Clément Lorieau) : authentification JWT, utilisateurs et rôles, structure pédagogique, groupes.
- **Notre fork ne l'avait jamais récupérée.** Il n'avait que le commit de départ du dépôt commun. C'est pour ça que `POST /auth/login` renvoyait 404 et que les 60 tests échouaient.
- **Deux points ouverts du 2026-12-02 n'avaient donc pas lieu d'être :**
  - « Décider qui implémente l'authentification » : elle est déjà codée dans le dépôt commun.
  - « Il manque la table `refresh_tokens` » : l'API commune n'utilise pas de table. Elle garde les jetons révoqués en mémoire (`backend/security.py`).
- **Leçon pour le groupe :** vérifier le dépôt commun avant d'ouvrir un point bloquant. Ce contrôle n'avait pas été fait depuis la création du fork.

### Ce qui a été fait

- **Fusion du dépôt commun dans la branche `mehdi_dev`.** C'est le commit `ba93ac7`.
- **Un seul conflit, dans `docker-compose.yml`.** On garde nos deux scripts de base (`01_init.sql` puis `02_projet_a.sql`) et le service `frontend`. On ajoute la variable `JWT_SECRET` du dépôt commun.
- **Le dossier `backend/` est maintenant identique à celui du dépôt commun.**

### Mesures après la fusion

- **L'API expose 23 chemins et 41 opérations.** Avant, il n'y avait que `/health` et `/roles`.
- **Le login fonctionne.** `POST /auth/login` avec le compte de démonstration renvoie 200. `GET /users/me` renvoie 401 sans jeton et 200 avec.
- **`tests/projet_a` : 4 réussis, 56 en échec, en 22,6 s.** Avant : 60 échecs en 20,8 s. Les échecs viennent maintenant des routes du projet A, qui renvoient 404 parce qu'elles ne sont pas encore codées.
- **Les 4 tests réussis sont des faux positifs.** Ce sont les 4 tests « ressource inconnue, donc 404 » : `test_volume_inconnu_404`, `test_ue_inconnue_404`, `test_inconnu_404` et `test_run_inconnu_404`. Ils passent parce que la route n'existe pas, pas parce qu'elle est correcte. Le vrai point de départ reste donc 0 route du projet A.

### Écarts relevés, à régler avec les autres groupes

- **Notre proposition de contrat d'authentification ne décrit pas l'API commune telle qu'elle est codée.** `docs/openapi-auth.yaml` (H-003) et le code diffèrent sur plusieurs points. Exemples :
  - durée du jeton d'accès : 15 min dans notre contrat, 30 min dans le code ;
  - format des erreurs : `{code, message, details}` dans notre contrat, `{"detail": ...}` dans le code ;
  - `DELETE /users/{user_id}` : désactive le compte dans notre contrat, le supprime dans le code ;
  - `GET /users/{user_id}` : dans notre contrat, absente du code ;
  - `GET /users` : liste paginée dans notre contrat, liste simple dans le code ;
  - compte désactivé au login : 401 dans notre contrat, 403 dans le code.
- **Avec le groupe 1, sur le projet A.** Le document commun dit `POST /services/generate`, avec des noms d'algorithmes en minuscules. Notre contrat et les tests disent `POST /assignments/generate`, avec des majuscules. Six routes de notre contrat ne sont pas dans le document commun.
- **`db/projet_a.sql` modifie deux tables du socle** (`programs.department_id` et `session_types.hetd_coefficient`). Les propositions H-001 à H-005 du `CHANGELOG.md` sont toujours au statut « PROPOSÉ ».

### Prochaines étapes

- Décider avec les 4 groupes ce qui fait foi pour l'authentification : le code commun, ou notre proposition de contrat.
- Régler avec le groupe 1 le nom de la route de génération et les six routes en plus.
- Le premier ticket mesuré (`/departments`) n'est plus bloqué par le login.

## 2026-12-27 : la grille de métriques passe à Claude Code

- **Qui :** El Mehdi, _à confirmer_.
- **Durée :** _à compléter_
- **Outils d'IA :** Claude Code (Opus 5.6, puis Opus 5.5), pour relire les grilles des groupes 1, 3 et 4, adapter la nôtre et vérifier les transcripts. Ce travail sur les documents n'est pas un run mesuré.

### Ce qui a été fait

- **Nouvelle grille du groupe 4 dans le dépôt :** `docs/metriques-groupe4.md`, version 2. La première décrivait encore l'outillage de la phase 1. Sur ses 7 lignes marquées « en place », 5 n'étaient plus vraies.
- **Colonnes de `journal/taches.csv` adaptées**, avant la première ligne. `backend` est retirée. `session`, `tokens_cache`, `cout_equiv_usd`, `sous_agents` et `modele_sous_agents` sont ajoutées.
- **Règle des trailers précisée :** `IA:` est obligatoire sur les commits de code du projet A, pas sur les documents ni sur les fusions.

### Ce qu'on a appris sur la mesure

- **Additionner les tokens ligne par ligne donne un résultat faux.** Dans un transcript de Claude Code, une même réponse est écrite sur plusieurs lignes, qui répètent ses tokens. Sur une vraie session, la somme naïve donne 1 798 658 tokens de sortie, au lieu de 603 936 : trois fois trop.
- **Le raccourci `opus` a changé de modèle.** Il donne maintenant Opus 5.6, alors que la décision du 2026-12-04 disait Opus 5.5. Pour des mesures comparables, il faut fixer le modèle par son identifiant exact.

### Où en est le groupe sur GitHub

- **La PR #2 est fusionnée dans `main`** depuis le 2026-12-04. Elle contient la première version de `mehdi_dev`, sans le login ni le passage à Claude Code.
- **M'hand a fait la même fusion du dépôt commun** le 2026-12-26, sur `mhand_dev`. Le contenu est identique à celui de notre commit `ba93ac7`. Ce n'était pas une faute de sa part : notre fusion n'est arrivée sur GitHub que le 2026-12-27.
- **C'est sa PR #3 qui apporte le login dans `main`.** Elle a été approuvée par El Mehdi puis fusionnée le 2026-12-27. La branche `mehdi_dev` a ensuite récupéré `main`, pour que sa PR ne montre que les documents et le ménage.
- **À retenir :** le même travail a été fait deux fois. Il faut annoncer qui prend quoi avant de commencer.

### Réglé le même jour

- **Le prof a accepté Claude Code** à la place du modèle local. _Date et forme de l'accord à compléter (oral, mail…)._
- **Le modèle de référence est Opus 5.5**, fixé par son identifiant exact avec `/model claude-opus-5-5`. Aucun ticket n'avait encore été mesuré, donc aucune mesure n'est à refaire.
- `docs/architecture-agentique.md` et `docs/metriques-groupe4.md` sont mis à jour.

### Prochaines étapes

- Valider la grille dans le groupe, puis la recopier dans le document commun.
- Demander au groupe 3 son script `tokens.py`, pour compter de la même façon.
- Décider qui code `/departments`, et créer le sous-agent codeur.

## 2026-12-27 (suite) : routes validées, architecture des agents, tickets

- **Qui :** El Mehdi.
- **Durée :** _à compléter_
- **Outils d'IA :** Claude Code (Opus 5.5), pour comparer les routes, écrire les fichiers des agents et les tickets. Ce travail sur les documents n'est pas un run mesuré. **Aucun code du projet A n'a été écrit.**

### Ce qui a été fait

- **Routes comparées avec le document commun `Plan_Projet_M2`** (partie « Socle commun Services », p. 40-41). Sur les 25 opérations de notre contrat, 18 y figurent à l'identique : elles sont validées. Les 7 autres attendent l'accord du groupe 1. `CHANGELOG.md` : H-005 passe à « VALIDÉ EN PARTIE », nouvelle entrée H-006. Un message pour le groupe 1 est prêt.
- **Architecture v0.4** (`docs/architecture-agentique.md`) :
  - `CLAUDE.md` : les règles de l'orchestrateur, lues par Claude Code au démarrage ;
  - `.claude/agents/codeur.md` (Sonnet 5.5) et `.claude/agents/relecteur.md` (Opus 5.5, lecture seule) ;
  - le planificateur et le testeur ne seront ajoutés que si une mesure le justifie, comme le prévoyait la section 10.
- **Les tests communs sont protégés trois fois :** une règle de `.claude/settings.json` interdit de les modifier avec les outils d'édition, l'orchestrateur vérifie `git status tests/`, et le conteneur de test les monte en lecture seule.
- **La commande de test est autorisée sans demande de permission**, mais seulement sous sa forme exacte.
- **Les tickets** sont dans `docs/taches-projet-a.md` : T-00 à T-06, les petits tickets des routes en attente (T-01b, T-03b, T-04b, T-05b) et les tâches sans code. La colonne « Qui » est à remplir par le groupe.

### Ce qu'on a appris

- **On peut fixer le modèle exact d'un sous-agent** dans sa fiche. Mais si l'orchestrateur indique un modèle au moment de l'appeler, ce choix passe devant : `CLAUDE.md` l'interdit.
- **Les tokens des sous-agents sont dans des fichiers à part** : `~/.claude/projects/<projet>/<session>/subagents/agent-<id>.jsonl`. Claude Code efface ces historiques au bout de 30 jours par défaut : le script de mesure ne doit pas trop tarder.
- **Git Bash sous Windows déforme les chemins passés à `docker -v`.** Il faut ajouter `MSYS_NO_PATHCONV=1` devant la commande. Vérifié sur le poste.
- **Une erreur de comparaison, corrigée le même jour.** La première comparaison disait que notre contrat n'avait pas le paramètre `academic_year_id` sur `GET /teachers/{user_id}/service`. Il y est, mais défini à part (paramètre partagé `AcademicYearIdRequired`) : le script ne l'avait pas vu. Leçon : un résultat produit par l'IA se vérifie à la source.

### Prochaines étapes

- Envoyer le message au groupe 1 (référent API), puis noter sa réponse dans le CHANGELOG.
- Faire un essai à une seule personne avec T-00, avant de lancer les autres tickets.
- Partager ces fichiers sur GitHub : branche, commit, PR.
- Répartir les tickets et les tâches sans code (colonne « Qui »).
- Écrire le script de mesure des tokens.

## 2026-12-28 : relecture de la PR #5 par Yousra

- **Qui :** Yousra (relecture de la PR #5, puis PR #6), El Mehdi (corrections, puis relecture de la PR #6).
- **Durée :** Yousra : environ 50 minutes pour la relecture et la PR #6, de 14 h 50 à 15 h 42 (heures du transcript). El Mehdi : _à compléter_.
- **Outils d'IA :** Claude Code (Opus 5.5), pour vérifier les remarques et corriger les fichiers, et un appel court au sous-agent codeur pour tester sa configuration. Ce n'est pas un run mesuré. **Aucun code du projet A n'a été écrit.**

### Ce que la relecture a trouvé

- **L'autorisation de la commande de test était trop large.** Elle finissait par un `*` placé dans les guillemets de `sh -c "..."` : on pouvait y glisser n'importe quelle commande, lancée sans demande de permission, dans un conteneur qui peut écrire dans `backend/` et joindre la base. Corrigé : un script `tools/run-tests.sh`, qui n'accepte qu'un nom de fichier `test_*.py`. C'est la seule commande autorisée, et les agents n'ont pas le droit de le modifier. Essayé avec 5 entrées piégées : toutes refusées.
- **Deux garde-fous étaient présentés comme acquis sans avoir été testés.** Testés le jour même :
  - la règle qui protège `tests/projet_a/` marche, à condition d'ouvrir Claude Code à la racine du dépôt (le `/` de la règle part de ce dossier). L'orchestrateur le vérifie maintenant ;
  - `omitClaudeMd` existe et marche : le codeur ne voit pas `CLAUDE.md`. Le même essai confirme que l'identifiant `claude-sonnet-5-5` fonctionne.
- **Un piège dans T-00.** Le dépôt commun renvoie ses erreurs au format `{"detail"}`, et FastAPI ne permet pas un traitement d'erreurs propre à un routeur. La solution, une classe de route à nous, est maintenant écrite dans le ticket.
- **Suite : la PR #6 de Yousra**, relue par El Mehdi et fusionnée le même jour.
  - L'orchestrateur vérifie maintenant aussi `git status` sur `tools/run-tests.sh` : la règle qui protège le script bloque les outils d'édition, pas les commandes shell.
  - Elle ajoute une règle pour lancer le script sans argument. D'après la doc officielle, la règle avec `*` couvrait déjà ce cas : on la garde par prudence, et on vérifiera pendant l'essai T-00.

### Ce qu'on a appris

- **Claude Code recopie aux sous-agents les derniers messages de l'humain à l'orchestrateur**, marqués « pour contexte seulement ». Constaté dans l'historique du sous-agent ; la doc officielle ne le dit pas. Conséquence : dans une session de ticket, on n'envoie à l'orchestrateur que la demande et ses réponses.
- **Une relecture humaine trouve ce que l'IA a laissé passer.** L'IA avait proposé l'autorisation trop large, en jugeant le risque limité à un conteneur jetable. En fait, ce conteneur peut écrire dans `backend/`.
- **Un garde-fou ne compte que s'il a été testé.** Un test sans risque : demander une modification avec un texte qui n'existe pas dans le fichier. Si la règle ne bloquait pas, rien ne serait changé.

### Prochaines étapes

- Fait le même jour : les PR #5 et #6 sont fusionnées. Chacun a relu la PR de l'autre.
- Ensuite, l'essai pilote T-00.

## 2026-12-28 (suite) : T-00, le premier ticket mesuré

- **Qui :** El Mehdi, superviseur du run.
- **Durée :** 35 minutes, du début du ticket à l'ouverture de la PR, dont 15 de préparation et de relecture (`journal/taches.csv`).
- **Outils d'IA :** Claude Code. L'orchestrateur (Opus 5.5) a fait travailler le codeur (Sonnet 5.5) et le relecteur (Opus 5.5), dans une session à part (`ceaa689d-c7e8-472c-92b9-8a4e73b81285`). C'est le premier run mesuré du projet A.

### Ce qui a été fait

- **T-00, la base commune du projet A :** `backend/projet_a/errors.py` convertit toutes les erreurs du projet A au format du contrat `{code, message, details}`. Un routeur vide par partie est branché dans `backend/main.py` (6 lignes `include_router` et une ligne d'import). PR #8, fusionnée le même jour.
- **Le run en chiffres :** les agents ont travaillé environ 17 minutes. 2 sous-agents, 1 boucle de correction, aucun fichier hors périmètre, aucune hallucination relevée. Estimation : 60 minutes ; temps réel : 35.
- **Les tests :** T-00 n'a pas de tests à lui. Les 60 tests communs donnent le même résultat avant et après : 4 réussis, et 56 échecs attendus, car aucune route n'existe encore.
- **Vérification indépendante**, dans une autre session : 11 cas d'erreur testés dans le conteneur de l'API (jeton absent ou invalide, données invalides, doublon, clé étrangère, contrainte, 404, `ApiError` avec des nombres décimaux). Tous sortent au format du contrat. Le cas 403 n'a pas pu être testé : la base n'avait pas d'utilisateur sans le rôle ADMIN. Les routes du socle gardent leur format `{"detail"}`.
- **Suivi :** les conseils du relecteur sont passés dans la fiche du codeur et dans les tickets (section « Conseils pour T-01 à T-06 »), avec un nouveau petit ticket, T-00b.

### Ce qu'on a appris

- **Le relecteur a trouvé un vrai bug que les tests ne voyaient pas.** Une erreur métier contenant des heures (des nombres décimaux venus de la base) aurait renvoyé une erreur 500 au lieu d'une 409. Le codeur l'a corrigé en une boucle. C'est tout l'intérêt d'une relecture indépendante, sur un autre modèle que le codeur.
- **Le codeur a écrit tous ses fichiers par une commande shell** (`cat > fichier`), pas avec l'outil d'écriture. Nos règles « interdit de modifier » ne voient que les outils d'édition : elles ne l'auraient pas arrêté. Il n'a touché que les fichiers autorisés, et le contrôle `git status` de l'orchestrateur restait en place. La fiche du codeur impose maintenant les outils Write et Edit.
- **Les sous-agents reçoivent une copie des derniers messages de l'humain** à l'orchestrateur (voir la section précédente). Pendant le run, le superviseur n'a donc envoyé que la demande et ses réponses.
- **Le temps réel (35 minutes) est bien en dessous de l'estimation (60 minutes).** Un seul ticket ne suffit pas pour conclure : à suivre sur les tickets suivants.
- **La PR #8 a été fusionnée sans relecture d'un camarade sur GitHub**, alors que la règle du groupe le demande. Le code avait quand même été relu par le relecteur IA, par le superviseur et par la vérification indépendante. Une relecture par un camarade est à demander après coup.

### Prochaines étapes

- T-01 à T-05 et T-00b peuvent commencer : chacun choisit son ticket (colonne « Qui »).
- Envoyer au groupe 1 les 7 routes en attente et les codes d'erreur génériques (T-GROUPE1).
- T-MESURE : remplir les colonnes de tokens de la ligne T-00 avant que Claude Code efface l'historique, au bout de 30 jours.
- Pendant un prochain run en mode normal, vérifier que `bash tools/run-tests.sh` se lance sans demande de permission.

## 2026-12-28 (suite) : T-04, les affectations

- **Qui :** Yousra, superviseure du run.
- **Durée :** 25 minutes, du début du ticket (17 h 06) à l'ouverture de la PR, dont 15 de relecture (`journal/taches.csv`).
- **Outils d'IA :** Claude Code. L'orchestrateur (Opus 5.5) a fait travailler le codeur (Sonnet 5.5) et le relecteur (Opus 5.5), dans une session à part (`325b33d9-d467-4a96-805a-59b45babe70b`). C'est le deuxième run mesuré.

### Ce qui a été fait

- **T-04 :** `GET` `POST` `/assignments`, `PUT` `DELETE` `/assignments/{id}` et `POST /assignments/validate`, dans `backend/projet_a/assignments.py` (258 lignes, seul fichier de code touché). PR #11, approuvée par El Mehdi et fusionnée le même jour.
- **Le run en chiffres :** 11 minutes de travail des agents, 2 sous-agents, 1 boucle de correction, aucun fichier hors périmètre, aucune hallucination relevée. 2,55 millions de tokens, dont 2,38 relus depuis le cache : 2,00 $ en équivalent API (mesuré après coup par `journal/mesure.py`). Estimation : 70 minutes ; temps réel : 25.
- **Les tests (`test_assignments.py`) :** 13 sur 14 au premier essai du codeur et à la fin. Le seul échec est attendu : `test_devalidation_par_admin` appelle `POST /assignments/unvalidate` (T-04b, en attente du groupe 1).
- **Le relecteur a donné un verdict BLOQUANT**, avec 3 défauts, corrigés en une boucle :
  - un groupe pouvait être affecté sans correspondre au volume : on pouvait ainsi dépasser le quota d'heures sans être bloqué ;
  - `YEAR_VALIDATED` bloquait toute l'année, alors que la validation se fait par département. Le contrôle se fait maintenant par année et par département (à valider avec le groupe 1) ;
  - `POST /assignments/validate` n'annonçait pas le format de sa réponse dans la doc.
- **Restent 6 défauts non bloquants** (détail dans `docs/relectures/T-04-affectations.md`) : pas de verrou dans `/validate` quand deux requêtes arrivent en même temps, seuil de sur-service différent de la vue `v_teacher_service`, affectation possible d'un utilisateur qui n'est pas enseignant, format de l'audit pas uniforme, `DELETE` qui ne contrôle pas `YEAR_VALIDATED`, listes de valeurs absentes de la doc. Plus 10 points à faire valider par le groupe 1 (T-GROUPE1).

### Ce qu'on a appris

- **Un test qui passe avant le code n'est pas forcément bon signe.** `test_volume_inconnu_404` passait déjà : la route n'existait pas, donc l'API répondait 404 pour une autre raison. Les tests « d'erreur » peuvent passer par hasard tant que la route manque.
- **Le relecteur a encore trouvé ce que les tests ne voyaient pas**, comme pour T-00 : les 3 défauts bloquants passaient les 13 tests. Deux tickets sur deux : la relecture indépendante sert vraiment.
- **Le temps réel est encore bien en dessous de l'estimation** (25 minutes pour 70 ; T-00 : 35 pour 60). Deux tickets, même tendance : on surestime le temps quand l'agent code.
- **VS Code joint tout seul le fichier ouvert au message.** `docs/metriques-groupe4.md` était ouvert : il a été envoyé avec « Fais le ticket T-04 », ce qui ajoute des tokens au run. Avant un run, fermer les fichiers ouverts.
- **La colonne `prompts` dépend du moment où on la remplit.** Le journal dit 2, le transcript en compte 3 : le troisième est la réponse de l'humain avec les temps, envoyée après l'écriture de la ligne.

### Prochaines étapes

- T-04b quand le groupe 1 aura validé `POST /assignments/unvalidate`.
- Faire valider par le groupe 1 la portée de `YEAR_VALIDATED` et les 10 points du rapport de relecture.

## 2027-01-02 : T-MESURE et T-CI, la mesure et les tests automatiques

- **Qui :** Yousra.
- **Durée :** environ 35 minutes en tout, pour T-MESURE, T-CI et ce journal, de 0 h 07 à 0 h 40 (heures du transcript).
- **Outils d'IA :** Claude Code (Opus 5.5), dans une session normale, sans l'orchestrateur : ces deux tâches ne touchent pas au code de l'application. Le code produit est marqué `IA: genere` dans les commits. Ce n'est pas un run mesuré.

### Ce qui a été fait

- **T-MESURE, `journal/mesure.py` (PR #12) :** le script lit le transcript d'un run et ceux de ses sous-agents, et remplit `tokens_entree`, `tokens_cache`, `tokens_sortie`, `cout_equiv_usd` et `duree_agent_s` dans `journal/taches.csv`. Il n'affiche jamais le texte des échanges. La ligne de T-04 est remplie. Celle de T-00 attend El Mehdi : le transcript est sur son poste.
- **T-CI, GitHub Actions (PR #13) :** à chaque PR et à chaque push sur `main`, la CI démarre la base et l'API, puis lance les 60 tests avec la même commande qu'en local (`bash tools/run-tests.sh`). Premier run sur GitHub : 40 échecs, 20 réussites, en 23 secondes, et CI verte.
- **La CI compare le résultat à une liste d'échecs attendus** (`.github/echecs-attendus.txt`) : aujourd'hui, 40 tests échouent exprès, parce que leurs tickets ne sont pas faits. La CI est rouge si un test hors liste échoue (régression), ou si un test de la liste passe (il faut retirer sa ligne). Chaque PR de ticket retire donc les lignes de ses tests.
- **Le tableau des tickets :** T-04 marqué fait, T-MESURE et T-CI pris par Yousra.

### Ce qu'on a appris

- **Le coût n'est pas toujours dans le transcript.** `docs/metriques-groupe4.md` disait que Claude Code écrit son coût (lignes `cost-state`). Le transcript de T-04 n'en a aucune : elles n'apparaissent que dans certaines sessions. Le script calcule donc le coût avec le tarif de l'API. Vérifié sur une session qui a une ligne `cost-state` : même coût au centième de centime. La grille de métriques est corrigée.
- **Compter chaque réponse une seule fois change beaucoup le résultat.** Sur T-04, additionner toutes les lignes donne 104 091 tokens de sortie au lieu de 40 969 : 2,5 fois trop.
- **Un outil de contrôle se teste sur une vraie sortie.** Le premier essai du comparateur de la CI sur un vrai run a échoué : avec l'option `-q`, pytest écrit sa dernière ligne sans les `===` attendus. Corrigé avant la PR, puis testé sur 4 cas (normal, régression, test réparé, pytest pas lancé).
- **Une CI qui tolère des échecs crée un nouveau risque :** un agent pourrait « réparer » une CI rouge en ajoutant un test à la liste des échecs attendus. Proposé dans la PR #13, à décider en groupe : protéger `.github/` comme `tests/projet_a/`.

### Prochaines étapes

- El Mehdi : lancer `python journal/mesure.py ceaa689d-c7e8-472c-92b9-8a4e73b81285 --ecrire` pour la ligne de T-00, avant l'effacement du transcript (vers le 27 janvier).
- Décider en groupe de la protection de `.github/`.
- Écrire `journal/stats.py` quand le journal aura plus de lignes.

---

## Décisions

| Date | Décision | Justification | Alternatives écartées ou à étudier |
| :--- | :--- | :--- | :--- |
| 2026-11-20 | 60 tests d'acceptation communs avec le groupe 1, écrits avant le code | Les mêmes tests pour le groupe classique et le groupe agentique rendent les métriques comparables | Des tests écrits par notre agent testeur |
| _à dater_ (grille de métriques) | Une tâche = une route du contrat = un ticket = une PR. Un sprint = les dates du tableau GitHub Projects | Une unité de mesure commune avec les autres groupes | n/a |
| 2026-12-04 (accepté par le prof, signalé le 2026-12-27 ; **à valider** en groupe) | Claude Code, avec l'abonnement Claude Pro, orchestre des sous-agents. Modèle de référence : Opus 5.5 (`claude-opus-5-5`), fixé le 2026-12-27 | _À compléter par le groupe._ Faits constatés : le serveur local ne démarre plus sur le poste de référence, et le modèle local a montré ses limites en phase 1 | L'outillage local de la phase 1, arrêté |
| 2026-12-27 (**à valider** en groupe) | Architecture v0.4 : l'orchestrateur (Opus 5.5) fait travailler un codeur (Sonnet 5.5) et un relecteur (Opus 5.5, lecture seule). Une session et un ticket par membre | Le moins de sous-agents possible pour commencer, comme prévu par la section 10 de l'architecture : moins de tokens, une mesure plus simple. Le relecteur tourne sur un autre modèle que le codeur, et il trouve ce que les tests ne voient pas (phase 1 : 9 tests sur 9, mais 5 défauts) | Les 4 sous-agents dès maintenant (le testeur n'a presque plus de rôle, les 60 tests communs existent déjà) ; une seule session sans sous-agent (pas de relecture indépendante) |
| 2027-01-02 (**à valider** en groupe) | La CI compare les résultats à une liste d'échecs attendus (`.github/echecs-attendus.txt`) au lieu d'exiger 60 tests verts | 40 tests échouent exprès tant que leurs tickets ne sont pas faits : une CI toujours rouge ne servirait à rien. La liste rend visible toute régression, et tout test réparé | Exiger 60 tests verts (toujours rouge) ; ne lancer que les tests des tickets finis (un test réparé pourrait recasser sans qu'on le voie) |
| 2027-01-02 | Le coût en équivalent API est calculé par `journal/mesure.py` avec le tarif de l'API, pas lu dans le transcript | Les lignes `cost-state` manquent dans certains transcripts (T-04). Le calcul donne le même résultat que Claude Code quand elles existent | Lire seulement `cost-state` (coût vide pour T-04) |

**Note :** les décisions de la phase 1 et leurs alternatives écartées sont dans `docs/phase1-bilan.md`, section 6. La décision du 2026-12-04 les remplace.
