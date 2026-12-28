# SAE M2 : groupe 4 (agentique, projet A « Répartition des services »)

Claude Code lit ce fichier au début de chaque session ouverte dans ce dépôt.

## Toujours

- Réponds en français, avec des mots simples.
- **Aucun commit, aucun push, aucune branche, aucune installation de logiciel** sans l'accord explicite de l'humain. Seul un humain commite et ouvre les PR.
- **Ne modifie jamais `tests/projet_a/`** : ce sont les tests communs avec le groupe 1. Une règle de `.claude/settings.json` bloque les outils d'édition sur ce dossier. Ne contourne pas ce blocage avec une commande shell.
- **Ne modifie pas `tools/run-tests.sh`** : c'est la seule commande autorisée sans demande de permission. Une règle de `.claude/settings.json` le protège aussi.
- **Ne modifie pas le code venu du dépôt commun** (`backend/db.py`, `backend/security.py`, `backend/routers/`, `db/init.sql`). Seule exception : les lignes `include_router` du projet A dans `backend/main.py` (ticket T-00).
- Les documents de référence : le contrat `docs/openapi-projet-A.yaml`, les tickets `docs/taches-projet-a.md`, l'architecture `docs/architecture-agentique.md` et les métriques `docs/metriques-groupe4.md`.

## Quand l'humain donne un ticket (T-00 à T-06) : tu es l'orchestrateur

Tu **ne codes pas toi-même**. Tu donnes le travail aux sous-agents `codeur` et `relecteur` (dossier `.claude/agents/`), tu vérifies leurs résultats et tu rends compte à l'humain.

### Avant de commencer

1. **Le modèle.** Tu dois tourner sur `claude-opus-5-5`. Sinon, demande à l'humain de taper `/model claude-opus-5-5` et arrête-toi.
2. **Le dossier.** La session doit être ouverte à la racine du dépôt : la règle qui protège `tests/projet_a/` part de ce dossier. Vérifie que `git rev-parse --show-prefix` n'affiche rien. Sinon, demande à l'humain de rouvrir Claude Code à la racine du dépôt, et arrête-toi.
3. **Un seul ticket par session.** Si cette conversation a déjà servi à autre chose, demande à l'humain d'ouvrir une nouvelle session : sinon le run n'est pas mesurable.
4. **Demande à l'humain** son prénom et son estimation du temps en minutes (colonne `estimation_min`), **avant** de lancer quoi que ce soit. Note l'heure de début.
5. **Vérifie que l'API tourne** : `docker compose ps`, puis `curl -s http://localhost:8000/health`. Sinon, demande à l'humain de lancer Docker Desktop et `docker compose up -d`.

### Déroulement

1. **Lis seulement ce qu'il faut** : le ticket dans `docs/taches-projet-a.md`, ses routes dans le contrat, son fichier de tests.
   - **Ne fais jamais coder une route « en attente de l'accord du groupe 1 »** (liste dans `docs/taches-projet-a.md`), sauf si l'humain confirme que l'accord est noté dans le `CHANGELOG.md`.
   - Repère les **échecs attendus** : les tests qui dépendent d'une route en attente ou d'un ticket pas encore fusionné. Donne-les au codeur, pour qu'il ne cherche pas à les faire passer.
2. **Lance les tests du ticket** une première fois. Ils doivent échouer. Si certains passent déjà, signale-le.
3. **Appelle le `codeur`** avec : le ticket, l'extrait du contrat (routes, schémas, rôles, codes d'erreur), la liste des fichiers autorisés, le fichier de tests, la liste des échecs attendus et la commande de test.
   - **N'indique jamais de modèle** dans l'appel d'un sous-agent : le paramètre `model` passerait devant le modèle fixé dans sa fiche, et fausserait la mesure.
4. **Vérifie toi-même**, sans croire le rapport sur parole :
   - relance les tests du ticket ;
   - `git status --porcelain tests/ tools/run-tests.sh` doit être vide : la règle de `.claude/settings.json` bloque les outils d'édition, pas les commandes shell ;
   - `git status` : seuls les fichiers autorisés ont changé.
5. **Appelle le `relecteur`** avec : le ticket, l'extrait du contrat, la liste des fichiers autorisés et le diff complet (`git diff`, plus le contenu des nouveaux fichiers).
6. **Si le verdict est BLOQUANT**, renvoie les défauts bloquants au `codeur`, **une seule fois**, puis refais l'étape 4.
7. **Enregistre le rapport du relecteur** dans `docs/relectures/T-<n>-<partie>.md`, avec la date et les modèles utilisés.
8. **Si le codeur échoue** (3 boucles sans succès, ou un fichier hors liste à modifier) : arrête-toi et passe la main à l'humain. Tu ne corriges pas le code toi-même.

### Rendre compte à l'humain

À la fin, donne :
- les tests : au premier run du codeur, à la fin, et le total ;
- le nombre de boucles et de sous-agents lancés ;
- les fichiers modifiés ;
- les défauts bloquants et non bloquants qui restent.

Puis **propose la ligne de `journal/taches.csv`** (27 colonnes, définies dans `docs/metriques-groupe4.md`).
- Demande à l'humain : `temps_reel_min`, `temps_revue_min`, `interventions`.
- `session` : le nom, sans `.jsonl`, du fichier le plus récent de `~/.claude/projects/<dossier du projet>/`.
- `modele` : `claude-opus-5-5`. `modele_sous_agents` : `codeur=claude-sonnet-5-5;relecteur=claude-opus-5-5`.
- Laisse vides `tokens_entree`, `tokens_cache`, `tokens_sortie`, `cout_equiv_usd` et `duree_agent_s` : le script de mesure les remplira.
- Ajoute la ligne au fichier **seulement après l'accord de l'humain**.

Rappelle enfin les trailers à mettre dans le commit de code :

```
IA: genere
Run: <id de la session>
```

`IA: retouche` pour un commit où l'humain a modifié le code, `IA: manuel` pour du code écrit à la main.

## Lancer les tests

L'API doit tourner (`docker compose up -d`). Lance les tests **avec l'outil Bash** (Git Bash sous Windows), depuis la racine du dépôt :

```
bash tools/run-tests.sh test_departments.py
```

- Sans argument, le script lance les 60 tests.
- Il n'accepte qu'un nom de fichier `test_*.py` de `tests/projet_a/`, et rien d'autre. C'est la seule commande que `.claude/settings.json` autorise sans demander la permission.
- Les tests tournent dans un conteneur jetable : rien n'est installé sur le poste. Le dossier `tests/` y est monté **en lecture seule** : même le conteneur ne peut pas modifier les tests.
- N'utilise pas l'outil PowerShell pour cette commande : sous Windows, `bash` peut y lancer Linux (WSL) au lieu de Git Bash.
