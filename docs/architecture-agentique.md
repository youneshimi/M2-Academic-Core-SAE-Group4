# Architecture agentique : groupe 4 (projet A)

> **Brouillon v0.3, à valider en groupe et avec le prof.** La v0.3 change l'outillage (décision du 2026-12-04) : **Claude Code orchestre des sous-agents**.
>
> Le reste ne change pas : l'unité de travail, les tests communs, les rôles, la supervision humaine et les mesures.
>
> Chaque choix est justifié par une mesure (voir `docs/journal.md` et `docs/phase1-bilan.md`) ou par une source. Les questions encore ouvertes sont regroupées en section 9.

## 1. Objectif et contraintes

**Objectif.** Développer le projet A (répartition des services) en écrivant le moins de code possible à la main, tout en **supervisant** les agents et en **mesurant** chaque étape.

**Contraintes, venant du cadrage, du socle commun et des décisions du groupe :**
- **Le contrat fait foi.**
  - Les routes à développer sont celles de `docs/openapi-projet-A.yaml` (H-005).
  - Le schéma est celui de `db/projet_a.sql` (H-002, H-004).
  - Les deux sont au statut PROPOSÉ. Une route n'est développée qu'une fois sa spec validée avec le groupe 1.
- **Les tests d'acceptation sont communs avec le groupe 1.**
  - Les 60 tests de `tests/projet_a/` sont écrits avant le code.
  - Aucun agent ne les modifie : ce sont eux qui rendent les deux groupes comparables.
- **L'orchestrateur est Claude Code**, avec l'abonnement Claude Pro.
  - Le modèle prévu est **Opus 5.5** (`claude-opus-5-5`).
  - Provisoirement, tant que le groupe y a accès, c'est **Fable 5.2** (`claude-fable-5-2`) qui est utilisé.
  - Le modèle exact est noté à chaque run : c'est une variable des mesures.
  - Ce choix est **à confirmer avec le prof** : le cadrage prévoyait un modèle local, sans abonnement payant.
- **Le code du projet est envoyé à un service en ligne** pendant les runs. En phase 1, tout restait sur le poste.
- **La phase 1** (du 2026-11-12 au 2026-12-02) utilisait un outillage local, arrêté depuis. Ce qui a été fait, mesuré et appris est dans `docs/phase1-bilan.md` : c'est un point de comparaison, jamais mélangé avec les nouvelles mesures.
- **Les algorithmes** (la répartition) sont conçus et compris par le groupe. **Aucun appel à un LLM** dans l'application.
- **Seul un humain fait des commits et ouvre les PR.** Aucun agent ne commite ni ne pousse.

## 2. Unité de travail

Définitions reprises de la grille de métriques :
- **Une tâche** = une route du contrat (ou un écran du front) = **un ticket** = **une PR**.
- **Un sprint** = l'intervalle de dates du tableau GitHub Projects.
- **Un run mesuré** = une session Claude Code ouverte pour un seul ticket : l'orchestrateur et ses sous-agents.
  - On note le modèle de l'orchestrateur et celui de chaque sous-agent.
  - Cette définition est à valider avec les autres groupes : la première grille parlait d'une session sur un modèle local.

## 3. Vue d'ensemble

```
 Ticket = une route de docs/openapi-projet-A.yaml (spec validée)
    │
    ▼
 ┌─────────────────────────────────────────┐   un humain lance la session
 │ Orchestrateur : la session Claude Code  │   et valide chaque étape
 │ (Opus 5.5 ; provisoirement Fable 5.2)   │
 └─────────────────────────────────────────┘
    │  il lance un sous-agent par rôle, avec seulement ce dont il a besoin
    ▼
 ┌───────────────┐   un humain valide le découpage
 │ Planificateur │──▶ sous-tâches minuscules (une route ou une fonction)
 └───────────────┘
    │
    ▼
 ┌───────────────┐   les tests de la route doivent ÉCHOUER au départ
 │   Testeur     │──▶ choisit les tests de tests/projet_a qui couvrent la route (lecture seule)
 └───────────────┘    et ajoute des tests complémentaires si besoin, relus par un humain
    │
    ▼
 ┌───────────────┐   tests + ruff après chaque modification, 3 boucles maximum
 │   Codeur      │──▶ le code
 └───────────────┘    au plafond sans succès : on passe la main à l'humain
    │
    ▼
 ┌───────────────┐   checklist issue de la phase 1 et du contrat
 │  Relecteur    │──▶ docs/relectures/PR-<n>-<route>.md
 └───────────────┘    défaut bloquant : retour au codeur (1 fois)
    │
    ▼
  un humain décide : il commite (trailers IA: et Run:) et ouvre la PR, ou il jette le code

 Tout au long :
 - le transcript de la session Claude Code (heure, modèle, tokens) ;
 - journal/taches.csv, une ligne par tâche.
```

## 4. Les rôles

| Rôle | Reçoit | Produit | Outil | Garde-fou |
| :--- | :--- | :--- | :--- | :--- |
| **Orchestrateur** | Le ticket | Il lance les sous-agents dans l'ordre et transmet à chacun son entrée | La session principale de Claude Code | <ul><li>il délègue : il n'écrit lui-même ni le code ni les tests ;</li><li>il s'arrête aux points de validation humaine</li></ul> |
| **Planificateur** | Le ticket et l'extrait de spec de la route | Une liste de sous-tâches, chacune limitée à une route ou une fonction | Sous-agent en lecture seule | Un humain valide le découpage |
| **Testeur** | La sous-tâche et l'extrait de spec | <ul><li>la liste des tests de `tests/projet_a` qui couvrent la route ;</li><li>si besoin, des tests complémentaires : cas limites, tests unitaires de l'algorithme en Python pur</li></ul> | Sous-agent, qui n'écrit que dans le dossier de tests du groupe 4 | <ul><li>les tests communs ne sont jamais modifiés ;</li><li>les tests ajoutés doivent échouer au départ ;</li><li>un humain les relit</li></ul> |
| **Codeur** | La sous-tâche, avec les tests en lecture seule | Le code | Sous-agent, qui lance les tests et ruff après chaque modification | 3 boucles de correction maximum, puis on passe la main |
| **Relecteur** | Le diff, la checklist et la liste des fichiers du ticket | Un rapport dans `docs/relectures/` : défauts bloquants ou non, hallucinations, fichiers hors périmètre | Sous-agent en lecture seule, puis vérification humaine | Un défaut bloquant renvoie au codeur une seule fois |
| **Superviseur (humain)** | Tout ce qui précède | <ul><li>les décisions ;</li><li>les commits avec trailers ;</li><li>la PR ;</li><li>la ligne de `journal/taches.csv`</li></ul> | git, GitHub | Le seul à commiter |

**Les sous-agents sont la partie conçue par le groupe.** Chacun est défini dans un fichier `.claude/agents/<rôle>.md`, qui fixe sa consigne, les outils auxquels il a droit et son modèle. Ces fichiers sont **à créer**.
- Un rôle en lecture seule ne reçoit pas les outils d'écriture.
- La limite du testeur à son dossier se règle avec les permissions de Claude Code. À défaut, elle se vérifie sur le diff.

### Checklist du relecteur

**Défauts constatés en phase 1** (détail dans `docs/phase1-bilan.md`, sections 4.4 et 4.6) :
- Les types Pydantic sont-ils les bons (`date`, pas `str`) ? La validation est-elle laissée à Pydantic ?
- Les erreurs de la base sont-elles interceptées (`UniqueViolation` donne 409), plutôt qu'un `SELECT` suivi d'un `INSERT`, qui pose un problème de concurrence ?
- Les fonctions existantes (`query()`) sont-elles réutilisées, sans duplication ?
- Reste-t-il des imports inutilisés ou placés dans des fonctions, des noms qui masquent des fonctions Python (`id`), du code mort ?
- La consigne est-elle respectée à la lettre ? Le diff contient-il des changements non demandés (imports réordonnés, par exemple) ?

**Conventions du contrat du projet A (H-005) :**
- **Format des erreurs.** Elles suivent le schéma `Error` du contrat (`code`, `message`, `details`), avec un code stable (`VOLUME_EXCEEDED`, `NOT_DRAFT`, `ALREADY_EXISTS`…). C'est vrai **aussi pour les 422** : le format par défaut de FastAPI (`detail`) n'est pas conforme.
- **Rôles.** Les rôles de `x-required-roles` sont appliqués, et « (soi) » limite un TEACHER à ses propres données.
- **Quotas.**
  - Le sur-service renvoie un avertissement (`warnings`, code `TEACHER_OVER_SERVICE`) sans bloquer.
  - Le dépassement du volume d'une UE bloque, avec une erreur 409 de code `VOLUME_EXCEEDED`.
- **Traçabilité.** Toute écriture sur une affectation est tracée dans `audit_logs`.
- **Écritures simultanées.** Les contrôles de quota sont protégés par un verrou `SELECT … FOR UPDATE`, comme dans le diagramme de séquence du contrat.
- **Documentation.** `response_model` est déclaré, pour que la doc OpenAPI générée corresponde au contrat.
- **Périmètre.** Seuls les fichiers du ticket ont été modifiés.

## 5. Règles de conception et leur justification

| Règle | Pourquoi |
| :--- | :--- |
| **Une route = un ticket = une PR** | C'est l'unité commune de la grille de métriques. Elle permet de compter par tâche (temps, tokens, boucles) et de comparer avec le groupe 1 |
| **Des tâches minuscules** (une route) | Une petite tâche se mesure, se relit et se compare mieux. La qualité de l'interface et du contexte donné à l'agent compte autant que le modèle : *SWE-agent* (Yang et al., NeurIPS 2024) |
| **Des tests écrits avant le code, jamais par le codeur** | <ul><li>Séparer le rédacteur des tests du programmeur améliore le résultat : *AgentCoder* (Huang et al., 2023).</li><li>Les tests communs avec le groupe 1 vont plus loin : aucun agent ne peut « réussir » en modifiant un test, et la comparaison reste juste.</li></ul> |
| **Une boucle de correction limitée** (3 essais) | Une correction guidée par un retour (les erreurs de test) améliore le code : *Reflexion* (Shinn et al., NeurIPS 2023). On la limite pour éviter les boucles sans fin |
| **Des rôles spécialisés, un sous-agent par rôle** | Le découpage en rôles, comme dans une équipe logicielle : *MetaGPT* (Hong et al., ICLR 2024) et *ChatDev* (Qian et al., ACL 2024) |
| **Un relecteur en plus des tests** | Mesuré en phase 1 : le code passait 9 tests sur 9 mais contenait 5 défauts, dont 2 bloquants, que les tests ne voyaient pas |
| **« Terminé » ne prouve rien** | Mesuré en phase 1 : un run s'est terminé sans erreur alors qu'il n'avait rien modifié. La réussite se juge avec les tests et le diff |
| **Un contexte contrôlé** | <ul><li>Chaque sous-agent part d'un contexte vide et ne reçoit que son entrée : le ticket, l'extrait de spec, la liste des fichiers.</li><li>Mesuré en phase 1 : un fichier ajouté automatiquement au contexte a coûté un appel inutile, puis a fait perdre une modification.</li></ul> |
| **Le modèle est noté à chaque run, sans mélange** | Opus 5.5 est le modèle prévu et Fable 5.2 le modèle provisoire. Des runs faits avec des modèles différents ne vont pas dans la même statistique. Ceux de la phase 1 restent à part |
| **Le modèle de chaque sous-agent se décide par une mesure** | Un rôle simple peut utiliser un modèle plus petit et moins cher : *FrugalGPT* (Chen, Zaharia, Zou, 2023). Voir la section 9 |
| **Aucun agent ne commite, ne pousse, ni n'installe de logiciel** | Sécurité et supervision : tout ce qui entre dans le dépôt est validé par un humain. Les agents peuvent lancer les tests et les linters |

## 6. Les outils

| Brique | Choix | Remarque |
| :--- | :--- | :--- |
| Orchestrateur | Claude Code, avec l'abonnement Claude Pro. Modèle prévu : Opus 5.5 ; provisoirement Fable 5.2 | Il lance les sous-agents et s'arrête aux points de validation humaine |
| Sous-agents | Un fichier par rôle dans `.claude/agents/`, **à créer** | Il fixe la consigne, les outils autorisés et le modèle de chaque rôle |
| Tests | `tests/projet_a/` (60 tests, rapport JUnit) et pytest-cov ; plus tard Schemathesis | Les tests unitaires de l'algorithme sont en Python pur |
| Qualité | ruff, radon, import-linter, vulture et knip (fichiers orphelins), SonarQube Cloud | ruff tourne dans la boucle du codeur |
| Sécurité | bandit, pip-audit, npm audit, gitleaks | En CI |
| Intégration continue | GitHub Actions | Tests, couverture, linters et sécurité à chaque PR |

## 7. Ce qu'on mesure

La référence est la **grille de métriques du groupe 4**, dans `docs/metriques-groupe4.md` (version 2, adaptée à Claude Code), à mettre en commun avec les autres groupes. Les données doivent sortir des outils eux-mêmes partout où c'est possible, pour limiter la saisie à la main.

| Source | Contenu | Écrit par | État |
| :--- | :--- | :--- | :--- |
| Transcript de la session Claude Code (`~/.claude/projects/<projet>/<session>.jsonl`) | Chaque réponse, avec l'heure, le modèle et les tokens (entrée, sortie, cache) | Claude Code, automatiquement | En place, vérifié le 2026-12-04. Le script d'extraction est à écrire |
| `journal/taches.csv` | Une ligne par tâche (colonnes ci-dessous) | L'orchestrateur, complété par le superviseur | En-tête créé |
| Trailers de commit | `IA: genere`, `IA: retouche`, `IA: manuel`, `Corrige: <sha>`, `Run: <id de session>` | Le superviseur | Obligatoires sur les commits de code du projet A, à partir du premier |
| `docs/relectures/` | Un fichier par PR, défauts classés par type | Le relecteur, vérifié par un humain | Créé à la première PR |
| `journal/stats.py` | Agrégation du journal, des trailers et de git | À écrire | n/a |
| `docs/retros/sprint-N.md` | Ce qui a marché, ce qui a coincé (avec les chiffres de `stats.py`), ce qu'on change dans l'architecture | Le groupe | Au premier sprint |
| `docs/phase1-bilan.md` | Ce qui a été fait et mesuré en phase 1 | n/a | Figé |

**Deux points à savoir sur les transcripts :**
- **Ils ne sont pas copiés tels quels dans le dépôt.** Ils sont sur le poste de la personne qui lance le run et peuvent contenir des informations personnelles. Un script en extrait seulement les chiffres.
- **Les tokens des sous-agents :** il reste à vérifier, au premier run, où ils sont enregistrés.

**Un piège de comptage :** une même réponse est écrite sur plusieurs lignes du transcript, qui répètent ses tokens. Il faut la compter une seule fois. Le détail et les chiffres sont dans `docs/metriques-groupe4.md`.

**Colonnes de `journal/taches.csv`, et qui les remplit :**

| Colonnes | Source |
| :--- | :--- |
| `date`, `tache`, `route`, `personne`, `estimation_min` | Le superviseur. L'estimation est notée **avant** de lancer l'agent |
| `temps_reel_min`, `temps_revue_min`, `interventions` | Le superviseur. Une intervention = chaque fois qu'il modifie le code ou relance l'agent avec une consigne corrective |
| `duree_agent_s`, `session`, `modele` | Le transcript. `session` est l'identifiant de la session (le même que dans le trailer `Run:`), et `modele` est l'identifiant exact, par exemple `claude-opus-5-5` |
| `sous_agents`, `modele_sous_agents` | L'orchestrateur : le nombre de sous-agents lancés et leur modèle |
| `boucles`, `prompts` | L'orchestrateur (boucles plafonnées à 3) et le transcript |
| `tokens_entree`, `tokens_cache`, `tokens_sortie`, `cout_equiv_usd` | Le transcript. `tokens_cache` compte les tokens relus depuis le cache |
| `tests_ok_premier_run`, `tests_ok_final`, `tests_total` | pytest, après la **première** génération du codeur puis à la fin |
| `succes_sans_intervention` | Oui seulement si la PR est acceptée sans aucune intervention. Repasse à non si la PR est refusée |
| `fichiers_hors_perimetre` | Le diff de la PR, comparé aux fichiers du ticket |
| `hallucinations` | Le relecteur, dans `docs/relectures/` |
| `pr`, `commentaire` | Le superviseur |

**Le coût.**
- Le coût réel est celui de l'abonnement Claude Pro, à noter par le groupe. Il n'est plus de 0 €.
- On continue de mesurer les tokens et le temps.
- Le coût en équivalent API reste indicatif. Tarifs publics relevés le 2026-11-03, à revérifier, par million de tokens en entrée et en sortie :
  - Opus 5.5 : 4 $ et 20 $ ;
  - Fable 5.2 : 8 $ et 40 $.

**Hygiène de mesure :**
- ouvrir une session neuve pour chaque ticket, sans contexte hérité d'un autre ticket ;
- noter le modèle de l'orchestrateur et celui de chaque sous-agent ;
- ne pas mélanger dans une même statistique les runs Fable 5.2, les runs Opus 5.5 et ceux de la phase 1 ;
- noter si la limite d'usage de l'abonnement interrompt un run ;
- juger la réussite avec les tests et le diff.

## 8. Ce qui dépend des autres groupes

- **L'authentification du socle.** Elle est codée dans le dépôt commun depuis le 2026-11-13, et dans notre fork depuis la fusion du 2026-12-04 (voir `docs/journal.md`). Le login ne bloque donc plus les tests du projet A. **Reste à régler :** notre proposition de contrat `docs/openapi-auth.yaml` (H-003) ne décrit pas l'API telle qu'elle est codée, par exemple sur la durée du jeton, le format des erreurs et la suppression d'un utilisateur.
- **La validation du contrat et du schéma (H-004, H-005) avec le groupe 1.** Les questions ouvertes du CHANGELOG changent certains tests, par exemple : valider une année avec des heures non couvertes, est-ce un blocage ou un avertissement ?
- **La révocation des jetons.** L'API commune garde les jetons révoqués en mémoire : ils sont oubliés quand le serveur redémarre. Notre proposition H-003 demandait une révocation stockée. C'est un point à remonter aux 4 groupes, pas une table à ajouter de notre côté.
- **La grille de métriques.** Notre version 2, adaptée à Claude Code, est dans `docs/metriques-groupe4.md`. Elle est à recopier dans le document commun et à valider avec les autres groupes.

## 9. Questions ouvertes

1. **L'accord du prof.** Le cadrage prévoyait un modèle local, sans abonnement payant. Accepte-t-il Claude Code ? C'est à régler **avant de mesurer**.
2. **Le modèle des sous-agents.** Le même que l'orchestrateur, ou un modèle plus petit pour les rôles simples ? À décider par une mesure.
3. **Le relecteur** doit-il utiliser un autre modèle que le codeur, pour ne pas relire son propre travail ?
4. **Le modèle de référence.** Les tickets faits avec Fable seront-ils refaits avec Opus, ou gardés comme une série à part ? Et quel Opus : le 2026-12-27, le raccourci `opus` de Claude Code donne `claude-opus-5-6`, pas Opus 5.5. Il faut en choisir un et le fixer par son identifiant exact.
5. **Les tokens de cache.** On propose une colonne à part, `tokens_cache`, comme le groupe 3. Il reste à vérifier avec lui qu'on compte de la même façon.
6. **Qui lance les runs ?** L'abonnement est personnel. Le rôle de superviseur peut-il tourner entre les membres du groupe ?
7. **Quel contrat d'authentification fait foi ?** Le code du dépôt commun et notre proposition `docs/openapi-auth.yaml` diffèrent. Il faut aligner l'un sur l'autre avec les 4 groupes, en passant par le changelog.
8. **Le rôle du testeur**, maintenant que les tests d'acceptation sont communs : se limite-t-il aux tests complémentaires et aux tests unitaires de l'algorithme ? Dans quel dossier ?

Questions réglées :
- **Le format des tickets** (depuis la v0.1). C'est une route du contrat par ticket, suivie dans GitHub Projects, avec une PR par ticket.
- **Les fichiers de la phase 1** (depuis la v0.3). Ils sont retirés du dépôt, et ce qui a été fait est gardé dans `docs/phase1-bilan.md`.
- **Qui implémente l'authentification du socle** (réglée le 2026-12-04). Elle est déjà codée dans le dépôt commun. Notre fork l'a récupérée par fusion.

## 10. Ordre de construction

1. **Valider ce document en groupe, et obtenir l'accord du prof** sur le changement d'outil.
2. **Créer les sous-agents** dans `.claude/agents/`, dans cet ordre : codeur, relecteur, testeur, planificateur. On mesure ce que chacun apporte.
3. **Le journal des tâches :** en-tête de `journal/taches.csv` (fait), script d'extraction des tokens et des durées depuis les transcripts, puis `journal/stats.py`.
4. **Comparer avec la phase 1 :** relancer la consigne `tools/prompts/demo_departments.txt` avec Claude Code, et comparer avec les deux runs de la phase 1 (`docs/phase1-bilan.md`, section 4.6).
5. **Premier ticket mesuré : `/departments`.** Le login est disponible depuis la fusion du 2026-12-04. C'est un CRUD simple, avec 5 tests dédiés en plus des contrôles d'accès.

## Références

- Yao et al., *ReAct: Synergizing Reasoning and Acting in Language Models*, ICLR 2023.
- Shinn et al., *Reflexion: Language Agents with Verbal Reinforcement Learning*, NeurIPS 2023.
- Hong et al., *MetaGPT: Meta Programming for a Multi-Agent Collaborative Framework*, ICLR 2024.
- Qian et al., *ChatDev: Communicative Agents for Software Development*, ACL 2024.
- Yang et al., *SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering*, NeurIPS 2024.
- Huang et al., *AgentCoder: Multi-Agent-based Code Generation with Iterative Testing and Optimisation*, arXiv:2312.13010, 2023.
- Chen, Zaharia, Zou, *FrugalGPT: How to Use Large Language Models While Reducing Cost and Improving Performance*, arXiv:2305.05176, 2023.
- Chen et al., *Evaluating Large Language Models Trained on Code* (HumanEval, pass@k), arXiv:2107.03374, 2021.
- Pour les métriques : les sources du document commun « Métriques », reprises par la grille du groupe 4.
