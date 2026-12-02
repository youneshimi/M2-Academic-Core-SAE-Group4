# Journal de bord : groupe 4 (agentique, projet A)

Une entrée par séance de travail. Le journal sert de trace pour le rapport et alimente les métriques : temps passé, usage de l'IA, décisions.

**À noter dans chaque entrée :** la date, qui, la durée, ce qui a été fait, les outils d'IA utilisés et pour quoi, les mesures, les problèmes rencontrés et les décisions prises.

Les décisions importantes vont aussi dans le tableau « Décisions » en bas, avec leur justification.

---

## 2026-11-12 : mise en place du modèle local et premier benchmark

- **Qui :** El Mehdi
- **Durée :** _à compléter_
- **Outils d'IA :**
  - Claude Code : analyse du projet, recherches, rédaction de `CHANGELOG.md`, de `docs/openapi-auth.yaml` et du script de benchmark ;
  - LM Studio avec Qwen3.5-9B : c'est le modèle mesuré.

### Ce qui a été fait

- Lecture du document de cadrage, du Google Doc Plan_Projet_M2 et du repo. Le groupe 4 est le groupe agentique du projet A. Son binôme est probablement le groupe 1, à confirmer.
- Préparation de propositions pour le socle commun, **pas encore envoyées** :
  - `CHANGELOG.md`, avec les propositions H-001 à H-003 ;
  - `docs/openapi-auth.yaml`, avec les 11 routes, vérifiées par un validateur OpenAPI.
- Installation de LM Studio et téléchargement de Qwen3.5-9B (GGUF Q4_K_M). Le serveur API tourne sur `http://localhost:1234/v1`.
- Écriture du script `tools/benchmark/bench_llm.py`, avec 3 tâches du projet A et leurs tests cachés.
- Installation d'**Aider 0.86.2** (agent de code), via `aider-install` dans un environnement isolé avec Python 3.12. Configuration commune dans `tools/aider/` :
  - le modèle local ;
  - le raisonnement désactivé ;
  - **aucun commit et aucune modification du `.gitignore`** ;
  - aucune commande shell proposée par le modèle ;
  - les journaux dans `logs/aider/`.
- Test de connexion réussi : Aider répond via LM Studio, 1 token reçu pour « OK » donc sans réflexion, et git n'a pas été modifié.

### Mesures

| Élément | Valeur |
| :--- | :--- |
| Machine | RTX 3070 Laptop (8 Go de VRAM), 16 Go de RAM |
| Modèle | `qwen/qwen3.5-9b`, GGUF Q4_K_M, contexte de 12 288 tokens |
| VRAM utilisée | 6,2 Go sur 8 |
| Vitesse | 17 à 21 tokens/s |
| Benchmark v1, raisonnement désactivé | **9 réussites sur 9**, 9,5 s par tâche en moyenne |
| Raisonnement activé (réglage par défaut) | 1 447 tokens de réflexion et 70 s sur une tâche triviale, **sans produire de code** (limite de tokens atteinte) |

Résultats bruts : `tools/benchmark/results/bench_20261112_204004.csv`.

### Problèmes et enseignements

- Qwen3.5 raisonne par défaut. Seul le paramètre `"reasoning_effort": "none"` désactive ce mode via l'API. Les méthodes `/no_think` et `chat_template_kwargs` sont ignorées.
- Les 3 tâches sont simples, une seule fonction chacune. Le 9 sur 9 prouve que l'installation marche, pas que le modèle est capable de travailler comme un agent.

### Essai 1 : Aider écrit les routes `/academic-years` en autonomie

**Protocole**
1. Les tests d'acceptation (9 tests) sont écrits **avant** le code, à partir de la spec, dans `backend/tests/test_academic_years.py`. Ils ont été vérifiés avec une implémentation de référence : 9 sur 9.
2. Aider (Qwen3.5-9B, format « whole », sans raisonnement) reçoit la consigne, voit les tests sans pouvoir les modifier, et les relance automatiquement après chaque modification.
3. Aucune intervention humaine pendant l'exécution. Journal complet : `logs/aider/essai1_academic_years.log`.

**Mesures**

| Métrique | Valeur |
| :--- | :--- |
| Tests au départ | 1 sur 9 (le test du 404 passait par hasard, la route n'existant pas) |
| **Tests à la fin** | **9 sur 9** (confirmé par une exécution indépendante) |
| Durée totale | 184 s, démarrage d'Aider et tests compris, dont **27 s de rechargement du modèle** (LM Studio l'avait déchargé pour inactivité) |
| Appels au modèle (journal LM Studio) | **4** : 2 pour coder (dont 1 inutile, voir plus bas) et **2 résumés de conversation cachés**, identiques entre eux |
| Tokens (journal LM Studio, la référence) | **~11,7k envoyés, ~2,55k reçus** |
| Tokens (affichés par Aider) | 6,4k envoyés, 1,75k reçus : **sous-estimés de 45 % et 30 %**, car les résumés ne sont pas comptés |
| Vitesse de génération | ~21 tokens/s, et ~1 000 tokens/s pour la lecture du prompt |
| Cycles de correction après échec des tests | 0 : les tests sont passés dès la première modification |
| Interventions humaines | 0 pendant l'exécution |
| Lignes modifiées | `backend/main.py` : +50, -1 |
| Commits faits par l'agent | 0 (protections actives) |

**Relecture du code : ce que les tests n'ont PAS détecté**
1. **Dates déclarées en `str` au lieu de `date`.** L'agent analyse les dates à la main (`datetime.fromisoformat` et `replace("Z", ...)`) au lieu de laisser Pydantic le faire. Il accepte aussi des dates avec heure, et renvoie un format d'erreur 422 différent du format standard de FastAPI.
2. **Concurrence.** Il vérifie que le label n'existe pas avec un `SELECT`, puis fait l'`INSERT`. Si deux requêtes arrivent en même temps avec le même label, la seconde provoque une erreur 500 au lieu de 409. Il faudrait intercepter `psycopg.errors.UniqueViolation`.
3. **Consigne non respectée.** On lui demandait d'utiliser `query()`, mais il a dupliqué le code de connexion pour l'`INSERT`.
4. **Petits défauts.** Un import placé dans la fonction, un paramètre nommé `id` qui masque une fonction Python, une ligne avec des espaces en trop, et pas de `response_model`, donc pas de schéma de réponse dans la doc OpenAPI.

**Enseignements**
- Le code « passe les tests » mais contient de la **dette technique**. Les tests seuls ne suffisent pas : il faut un **rôle de relecteur** dans l'orchestrateur, et un linter (ruff) dans la boucle.
- Il faut compléter les tests d'acceptation : format de date invalide, format d'erreur standard, schéma de réponse.
- En mode `--yes-always`, Aider ajoute automatiquement les fichiers cités dans le code (ici `docs/infos.md`, mentionné dans un commentaire), ce qui coûte un appel au modèle en plus. Il faut mieux contrôler le contexte.
- **Coûts cachés.** Aider fait des appels qu'il n'affiche pas : 2 résumés de conversation, dont un en double. Les métriques de tokens doivent donc être prises dans **le journal du serveur LM Studio**
  (`C:\Users\karka\.lmstudio\apps\bionic\server-logs\`), pas dans l'affichage d'Aider.
- **Hygiène de mesure.** LM Studio décharge le modèle quand il n'est pas utilisé, et le recharger prend 27 s. Avant chaque mesure, il faut charger le modèle à l'avance ou désactiver le déchargement automatique, sinon les durées ne sont pas comparables.
- **Vérification :** le journal de LM Studio confirme que toutes les requêtes (benchmark, test, essai) ont été traitées en local par `qwen/qwen3.5-9b`. Aucune clé OpenAI n'existe sur la machine. Le préfixe `openai/` dans la config désigne seulement le format de l'API.
- **Orientation.** Les détails du contrat (codes 201, 409 et 422, tri par date, format des réponses) ont été choisis par le groupe 4 seul. Ils ne figurent dans aucune spec validée par les 4 groupes. Le code de l'essai 1 sert donc à **mesurer l'agent**, pas à être gardé comme implémentation officielle. Le bon ordre : spec OpenAPI validée, puis tests tirés de la spec, puis l'agent.

### Prochaines étapes

- Annuler le code de l'essai 1 avant le vrai développement : `git restore backend/main.py backend/requirements.txt` et supprimer `backend/tests/`. À faire par le groupe, rien n'est commité.
- Ajouter le rôle de relecteur et ruff, puis refaire l'essai pour comparer.
- Contacter le groupe 1 et envoyer les propositions pour le socle commun.
- Benchmark : mesurer le mode raisonnement et tester un 2e modèle (`Qwen2.5-Coder-7B-Instruct`).

---

## 2026-11-13 : préparation de la démo

- **Qui :** El Mehdi
- **Durée :** _à compléter_
- **Outils d'IA :** Claude Code, pour le guide de démo et le fichier de consigne.

### Ce qui a été fait

- La consigne de l'essai 1 est enregistrée dans `tools/aider/prompts/essai1_academic_years.txt`. On peut ainsi relancer l'essai en une commande, avec `--message-file`.
- Deux exécutions du benchmark, raisonnement désactivé, un essai par tâche : 3 réussites sur 3 à chaque fois.

### Mesures

| Exécution | VRAM utilisée au départ | palindrome | hetd | service_balance |
| :--- | :--- | :--- | :--- | :--- |
| 16:08, modèle non chargé | 172 Mo | 27,3 s (6 tokens/s) | 8,3 s | 12,4 s |
| 16:13, modèle déjà chargé | 6 270 Mo | 5,8 s (14 tokens/s) | 7,9 s | 11,4 s |

Résultats bruts : `tools/benchmark/results/bench_20261113_160858.csv` et `bench_20261113_161336.csv`.

**Enseignement :** le premier appel à froid coûte environ 21 s de plus, le temps de charger le modèle. Ça confirme la règle d'hygiène : charger le modèle avant de mesurer.

---

## 2026-11-20 : mise en commun du projet A (branche `yousra`)

- **Qui :** Yousra Jamhour (commit `925c2f3`), avec les référents du groupe 4 : Mhand (data, DE) et Touil (API, DFS).
- **Durée :** _à compléter_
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
- **`tools/aider/run-aider.ps1`** : il lance Aider sur trois backends et journalise chaque session dans `logs/aider/runs.jsonl`.
  - `local` : LM Studio sur la RTX 3070, via Tailscale ;
  - `kaggle` : le secours, avec `tools/kaggle/serve_qwen.ipynb` ;
  - `groq` : le développement seulement.
- **`docs/contrat-api-uml.pdf`** : le contrat et 9 diagrammes UML. Il est généré par `docs/build_contrat_pdf.py`, et le prompt utilisé est dans `docs/prompt-contrat-api-uml.md`.
- **`CHANGELOG.md`** : les propositions H-001 à H-005, toutes au statut PROPOSÉ, et les questions ouvertes à trancher avec le groupe 1.

---

## 2026-12-02 : alignement des documents du groupe 4 sur les décisions communes

- **Qui :** _à compléter_
- **Durée :** _à compléter_
- **Outils d'IA :** Claude Code, pour :
  - lire la branche `yousra` et les documents de métriques ;
  - mettre à jour les documents ;
  - vérifier les réglages d'Aider.

### Ce qui a été fait

- **Lecture :**
  - toute la branche `yousra` ;
  - les documents « Mise au propre métriques » : le document commun, celui du groupe 1, et les grilles des groupes 3 et 4.
- **`docs/architecture-agentique.md`, passé en v0.2.** Il reprend :
  - les définitions de la grille : une tâche = une route = un ticket = une PR ;
  - les tests communs ;
  - les trois backends ;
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

### Vérification des réglages Aider de la branche `yousra`

**Protocole :** un faux serveur OpenAI local enregistre le corps des requêtes. Aider est lancé une fois avec la config de `yousra`, une fois avec la config v1 (`tools/aider/model.settings.yml`). Le vrai modèle n'est jamais appelé.

| Point vérifié | Config `yousra` | Config v1 |
| :--- | :--- | :--- |
| `reasoning_effort: none` envoyé au serveur | **Non** : litellm le supprime sans prévenir | Oui, placé dans `extra_body` |
| `.gitignore` modifié par Aider avec `--yes-always` | **Oui** : il ajoute `.aider*` | Non, grâce à `gitignore: false` |

**Conséquences :**
- Avec la config `yousra`, Qwen raisonne à chaque run. Le benchmark du 2026-11-12 a montré qu'il épuise alors ses tokens sans écrire de code.
- Le motif `.aider*` ignorerait aussi `tools/aider/.aider.conf.yml` et `.aider.model.settings.yml`.
- Chaque run compterait un fichier modifié hors périmètre.

**Correction :** deux lignes, détaillées dans `docs/architecture-agentique.md`, section 6. Elle a été appliquée après la fusion (voir l'entrée suivante).

**Non vérifié :** le comportement de Groq et d'Ollama (Kaggle) avec ce paramètre. À contrôler au premier run, en regardant les tokens de raisonnement.

### Points relevés pour le groupe

- **Le `CHANGELOG.md` local bloquait l'intégration.** C'était la version du 12/11, non suivie par git. Git refuse d'intégrer une branche qui ajoute un fichier déjà présent sans être suivi (testé). Il a été supprimé le 2026-12-02.
- **L'outillage Aider existe en double.**
  - En local, la version v1 : `tools/aider/aider.conf.yml`, `model.settings.yml`, `model.metadata.json`.
  - Sur `yousra` : `.aider.conf.yml`, `.aider.model.settings.yml`, `run-aider.ps1`.
  - Il faut garder la version de `yousra`, une fois corrigée. `model.metadata.json` (contexte de 12 288 tokens) peut y être repris.
- **Le code de l'essai 1 est toujours là** : `backend/main.py`, `backend/requirements.txt` et `backend/tests/`. Il faut l'annuler avant le premier ticket.
- **L'authentification du socle est un prérequis.** Tous les tests du projet A commencent par `POST /auth/login`. Il faut décider qui l'implémente.
- **Il manque la table `refresh_tokens`**, nécessaire au refresh révocable de H-003.
- **Les tests de `tests/projet_a/` se lancent depuis le poste**, pas dans le conteneur. Il faut pytest, httpx et psycopg sur chaque poste, et leur installation demande l'accord du groupe.

### Prochaines étapes

- ~~Intégrer la branche `yousra` par une PR, puis corriger les deux réglages Aider.~~ Fait : voir l'entrée suivante.
- Faire valider H-001 à H-005 : le groupe 1 pour le projet A, les 4 groupes pour le socle.
- Décider qui implémente l'authentification.
- Écrire `journal/stats.py` et brancher la CI (GitHub Actions).

---

## 2026-12-02 (suite) : fusion de la PR #1 et correction de la config Aider

- **Qui :** Yousra pour la fusion. _À compléter_ pour la récupération et l'adaptation.
- **Durée :** _à compléter_
- **Outils d'IA :** Claude Code, pour contrôler la fusion, corriger la config et la revérifier.

### Ce qui a été fait

- **Contrôle de la fusion.** `git diff 925c2f3 2c0a709` est vide : ce qui a été fusionné est exactement ce qui avait été relu le matin. Les constats de l'entrée précédente restent valables.
- **La branche distante `ysh_dev`** pointe sur l'ancien `main` (`1d9de9b`). Il n'y a rien à y intégrer.
- **Correction appliquée** dans les fichiers suivis par git :
  - `tools/aider/.aider.model.settings.yml` : `reasoning_effort: none` sous `extra_body`, pour les deux modèles ;
  - `tools/aider/.aider.conf.yml` : `gitignore: false`.
  
  Les fins de ligne CRLF des fichiers sont conservées. **Rien n'est commité.**
- **Revérification**, avec le même protocole : faux serveur OpenAI, dépôt jetable avec le `.gitignore` de `main`, Aider lancé avec `--yes-always`.

| Point vérifié | Avant (config fusionnée) | Après correction |
| :--- | :--- | :--- |
| `reasoning_effort` envoyé au serveur | Absent | `none`. Aider affiche « reasoning none » au démarrage |
| `max_tokens` envoyé | 4096 | 4096 |
| `.gitignore` modifié par Aider | Oui (`.aider*` ajouté) | Non : empreinte SHA-1 identique avant et après |

- **Docs mises à jour :** `docs/architecture-agentique.md`, sections 6, 7 et 10.

### Reste à faire

- **Committer les deux fichiers corrigés.** C'est à un membre du groupe de le faire, après accord.
- ~~Supprimer les doublons locaux de la config v1~~ : `tools/aider/aider.conf.yml` et `model.settings.yml`, qui n'étaient pas suivis par git, ont été supprimés le 2026-12-02.
  - `model.metadata.json` est gardé.
  - La config commune ne déclare pas de `model-metadata-file`. Aider ne connaît donc ni le contexte de 12 288 tokens ni le coût nul. Ça n'empêche pas de travailler, mais Aider ne prévient pas quand le contexte déborde.
- ~~Annuler le code de l'essai 1~~ : fait, voir l'entrée suivante.
- Les autres points de l'entrée précédente restent ouverts : l'authentification, `refresh_tokens`, les dépendances de test et `stats.py`.

---

## 2026-12-02 (suite) : préparation d'une démo, et état de départ des tests

- **Qui :** _à compléter_. **Outils d'IA :** Claude Code.
- **Essai 1 annulé.** `backend/main.py` et `backend/requirements.txt` sont revenus à la version de `main`, et `backend/tests/` est supprimé. Le code généré est gardé dans `logs/aider/essai1_code.patch`, pour la critique du code produit par l'IA.
- **La base a été recréée** avec `docker compose down -v` puis `up`. Les tables du projet A (`departments`, `teacher_profiles`, `teacher_wishes`, `assignment_runs`, `service_assignments`) et les deux vues sont présentes.
- **Les tests du projet A ont été lancés dans un conteneur jetable.** pytest et httpx y sont installés, rien n'est installé sur le poste :
  ```
  docker compose run --rm --no-deps -v "${PWD}/tests:/tests" -e API_URL=http://backend:8000 -e DATABASE_URL=postgresql://sae:sae@db:5432/sae backend sh -c "pip install -q pytest httpx; python -m pytest /tests/projet_a -q -p no:cacheprovider"
  ```
  **Résultat : 60 échecs sur 60, en 20,8 s**, tous pour la même cause : `POST /auth/login` renvoie 404. C'est l'état de départ attendu, avec les tests écrits avant le code. Ça confirme que le login est le prérequis de toutes les routes du projet A.
- **Le modèle a été préchargé** (`lms load qwen/qwen3.5-9b --context-length 12288`, en 20,4 s), puis un appel de chauffe a répondu en 0,8 s.
- **`tools/aider/.env` a été créé**, ignoré par git, avec `LOCAL_API_BASE=http://localhost:1234/v1`, car le modèle tourne sur ce poste.
- **La consigne de démo est dans `tools/aider/prompts/demo_departments.txt`.** Elle demande `GET /departments` et `GET /departments/{id}`, sans authentification, et elle est **hors protocole**.
  - Comme `run-aider.ps1` écrit `measured: true` pour le backend `local`, la consigne commence par « DÉMO hors protocole ». Ce marqueur, repris dans `runs.jsonl`, permet à `stats.py` d'écarter ce run.
  - Il ne faut pas mettre de guillemets doubles dans une consigne passée par `-Message` : PowerShell 5.1 les abîme en les transmettant à Aider.

### Premier run de démo (14 h 16) : du code correct, mais perdu

Session `logs/aider/20261202-141651-local` : 72,8 s, code de sortie 0, et **aucune modification** de `backend/main.py`.

- **Appel 1** (2,4k tokens envoyés, 520 reçus) : le modèle renvoie un `main.py` complet et correct, avec les deux routes et le 404 au format `{code, message, details}`.
- **Pourquoi c'est perdu.** En format `whole`, le modèle recopie tout le fichier, y compris la docstring de `main.py` qui cite `docs/infos.md`.
  - Aider détecte cette mention et demande « Add file to the chat? ». La réponse a été oui, le choix par défaut.
  - Dans `base_coder.py` (lignes 1561 à 1585), dans ce cas Aider renvoie le modèle au travail **avant** d'enregistrer les modifications.
- **Appel 2** (4,1k envoyés, 177 reçus) : le modèle répond qu'il n'y a rien à changer dans `infos.md`, et ne renvoie pas `main.py`. La modification est perdue.
- **Enseignements :**
  - Il faut répondre **N** (ou **D**, « ne plus demander ») à cette question, ou retirer la mention de la docstring. C'est le même mécanisme que l'appel inutile de l'essai 1.
  - **Un code de sortie 0 ne veut pas dire que la tâche a réussi.** Le succès doit se mesurer avec les tests et le diff, jamais avec le code de sortie.
  - Le run reste dans `runs.jsonl`, sans retouche, comme une trace honnête.

### Deuxième run de démo (14 h 21) : appliqué, mais la consigne n'est pas respectée

Session `logs/aider/20261202-142138-local` : 46,2 s. La réponse à « Add file to the chat? » a été **N**, et la modification a été appliquée. Les deux routes répondent.

**Relecture du diff :**
- **La consigne n'est pas respectée.** Le 404 utilise `HTTPException(detail={...})`, qui produit `{"detail": {"code": ..., ...}}`. Le contrat attend `{code, message, details}` à la racine du corps, et la consigne demandait explicitement `JSONResponse`.
- **Un import mort :** `JSONResponse` est importé mais pas utilisé, ce que ruff (F401) aurait signalé. `HTTPException` et `status` ont été ajoutés en plus.
- **Les imports ont été réordonnés sans raison** (`psycopg` est passé après `fastapi`) : ça fait du bruit dans le diff.

**Variabilité :** le premier run, avec la même consigne, avait produit un 404 conforme avec `JSONResponse`. Avec un modèle de 9B, un seul run ne suffit pas pour juger : il faut plusieurs runs par tâche, et des tests qui vérifient le format d'erreur (c'est le cas de `tests/projet_a`).

**Remise à zéro après la démo :**
- `git restore backend/main.py` ;
- suppression des deux départements de démo ;
- séquence `departments_id_seq` remise à 1.

Les sessions de démo restent dans `logs/aider/`.

---

## Décisions

| Date | Décision | Justification | Alternatives écartées ou à étudier |
| :--- | :--- | :--- | :--- |
| 2026-11-12 | Ne pas utiliser Ruflo | Il est pensé pour Claude Code, qui demande un abonnement payant. Le cadrage demande de *concevoir* notre propre architecture. Ce serait difficile à défendre à l'oral | n/a |
| 2026-11-12 | Un orchestrateur conçu par le groupe et écrit par les agents | Le cadrage exige de « concevoir, utiliser et superviser ». On garde le contrôle total sur ce qu'on mesure | Ruflo, CrewAI, LangGraph : à comparer dans l'état de l'art |
| 2026-11-12 | Modèle local sur la RTX 3070 (LM Studio + Qwen3.5-9B) | Gratuit, disponible tout de suite, outil conseillé par le prof, et meilleure machine du groupe | Le 27B du prof ne tient pas dans 8 Go. Le MoE de 30B ne marche pas avec 16 Go de RAM |
| 2026-11-12 | Pas d'Oracle VPS gratuit pour faire tourner le modèle | 2 cœurs ARM et 12 Go de RAM, sans GPU | Possible plus tard pour héberger l'application déployée |
| 2026-11-12 | Options cloud gardées en réserve, pour une cascade de modèles (FrugalGPT) | Modal (30 $ par mois, les meilleures performances), Kaggle (~30 h par semaine), API gratuites (Groq, Gemini). À valider avec le prof | Location de GPU chez RunPod (payante) |
| 2026-11-12 | Aider comme agent de code, piloté par notre orchestrateur | Fonctionne avec les petits modèles locaux, se pilote en ligne de commande, journalise tout, open source | Bionic (interface graphique, fermé), OpenHands (lourd), Cline (gros prompts) |
| 2026-11-12 | Format d'édition « whole » pour le modèle de 9B | Le plus fiable pour un petit modèle | « diff » : à comparer en mesurant le taux d'erreurs |
| 2026-11-12 | Raisonnement désactivé par défaut pour les agents | Mesuré : sur une tâche simple, le raisonnement épuise les tokens sans produire de code | À mesurer aussi sur des tâches difficiles avant de trancher |
| 2026-11-20 | Le modèle de référence est servi par la RTX 3070 et joint via Tailscale (backend `local`) | Une seule machine du groupe a un GPU NVIDIA. Aider tourne sur n'importe quel laptop | VPS Oracle (pas de GPU) |
| 2026-11-20 | Kaggle en secours, avec le même GGUF et le même contexte | Les mesures restent comparables si la RTX 3070 est indisponible | Modal (payant au-delà du crédit) |
| 2026-11-20 | Groq (Qwen3 32B) seulement pour développer l'orchestrateur, exclu des mesures (`measured: false`) | C'est un autre modèle : ses mesures ne seraient pas comparables | Mesurer aussi sur Groq |
| 2026-11-20 | 60 tests d'acceptation communs avec le groupe 1, écrits avant le code | Les mêmes tests pour le groupe classique et le groupe agentique rendent les métriques comparables | Des tests écrits par notre agent testeur |
| _à dater_ (grille de métriques) | Une tâche = une route du contrat = un ticket = une PR. Un sprint = les dates du tableau GitHub Projects | Une unité de mesure commune avec les autres groupes | n/a |
| _à dater_ (grille de métriques) | Coût de 0 € : on mesure les tokens, le temps de génération et le débit, avec un coût en équivalent API à titre indicatif | Le modèle est local et gratuit | n/a |
| 2026-12-02 (découle de la grille) | L'essai 1 reste hors protocole : pas de ligne dans `journal/taches.csv` | Sa route n'est pas dans le contrat, et il n'y a pas eu de PR | Le compter comme première tâche |
| 2026-12-02 (appliqué en local, **à valider** au commit) | Dans la config Aider commune : `reasoning_effort` dans `extra_body`, et `gitignore: false` | Vérifié avant et après correction : sinon, le raisonnement reste actif et Aider modifie le `.gitignore` | n/a |
