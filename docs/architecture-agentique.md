# Architecture agentique : groupe 4 (projet A)

> **Brouillon v0.2, à valider en groupe.** La v0.2 aligne la v0.1 sur les décisions communes :
> - le contrat et le schéma du projet A ;
> - les tests d'acceptation partagés avec le groupe 1 ;
> - l'accès au modèle (Tailscale, Kaggle, Groq) ;
> - la grille de métriques du groupe 4.
>
> Chaque choix est justifié par une mesure (voir `docs/journal.md`) ou par une source. Les questions encore ouvertes sont regroupées en section 9.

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
- **Un seul modèle de référence pour les mesures :** Qwen3.5-9B (GGUF Q4_K_M, contexte de 12 288 tokens).
  - Il est servi par LM Studio sur la RTX 3070 et joint via Tailscale.
  - En secours, le même fichier tourne sur Kaggle.
  - Groq (un autre modèle) sert seulement à développer l'orchestrateur, et ses sessions sont exclues des mesures.
- **Les algorithmes** (la répartition) sont conçus et compris par le groupe. **Aucun appel à un LLM** dans l'application.
- **Seul un humain fait des commits et ouvre les PR.** Les agents ne touchent jamais à git.

## 2. Unité de travail

Définitions reprises de la grille de métriques :
- **Une tâche** = une route du contrat (ou un écran du front) = **un ticket** = **une PR**.
- **Un sprint** = l'intervalle de dates du tableau GitHub Projects.
- **Un run mesuré** = une session Aider lancée sur le modèle de référence (backend `local` ou `kaggle`). Les sessions `groq` sont marquées `measured: false` dans `logs/aider/runs.jsonl`.

## 3. Vue d'ensemble

```
 Ticket = une route de docs/openapi-projet-A.yaml (spec validée)
    │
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
 │   Codeur      │──▶ le code, via tools/aider/run-aider.ps1 -Backend local
 │   (Aider)     │    au plafond sans succès : on passe la main à l'humain
 └───────────────┘
    │
    ▼
 ┌───────────────┐   checklist issue de l'essai 1 et du contrat
 │  Relecteur    │──▶ docs/relectures/PR-<n>-<route>.md
 └───────────────┘    défaut bloquant : retour au codeur (1 fois)
    │
    ▼
  un humain décide : il commite (trailers IA: et Run:) et ouvre la PR, ou il jette le code

 Tout au long :
 - logs/aider/runs.jsonl, une ligne par session Aider ;
 - journal/taches.csv, une ligne par tâche.
```

## 4. Les rôles

| Rôle | Reçoit | Produit | Outil | Garde-fou |
| :--- | :--- | :--- | :--- | :--- |
| **Planificateur** | Le ticket et l'extrait de spec de la route | Une liste de sous-tâches, chacune limitée à une route ou une fonction | Appel direct au LLM | Un humain valide le découpage |
| **Testeur** | La sous-tâche et l'extrait de spec | <ul><li>la liste des tests de `tests/projet_a` qui couvrent la route ;</li><li>si besoin, des tests complémentaires : cas limites, tests unitaires de l'algorithme en Python pur</li></ul> | Aider, autorisé à écrire seulement dans le dossier de tests du groupe 4 | <ul><li>les tests communs ne sont jamais modifiés ;</li><li>les tests ajoutés doivent échouer au départ ;</li><li>un humain les relit</li></ul> |
| **Codeur** | La sous-tâche, avec les tests en lecture seule | Le code | Aider (format `whole`) via `tools/aider/run-aider.ps1`, avec tests et ruff automatiques | 3 boucles de correction maximum, puis on passe la main |
| **Relecteur** | Le diff, la checklist et la liste des fichiers du ticket | Un rapport dans `docs/relectures/` : défauts bloquants ou non, hallucinations, fichiers hors périmètre | Appel direct au LLM, puis vérification humaine | Un défaut bloquant renvoie au codeur une seule fois |
| **Superviseur (humain)** | Tout ce qui précède | <ul><li>les décisions ;</li><li>les commits avec trailers ;</li><li>la PR ;</li><li>la ligne de `journal/taches.csv`</li></ul> | git, GitHub | Le seul à commiter |

### Checklist du relecteur

**Défauts constatés lors de l'essai 1** (détail dans `docs/journal.md`, entrée du 2026-11-12) :
- Les types Pydantic sont-ils les bons (`date`, pas `str`) ? La validation est-elle laissée à Pydantic ?
- Les erreurs de la base sont-elles interceptées (`UniqueViolation` donne 409), plutôt qu'un `SELECT` suivi d'un `INSERT`, qui pose un problème de concurrence ?
- Les fonctions existantes (`query()`) sont-elles réutilisées, sans duplication ?
- Reste-t-il des imports dans des fonctions, des noms qui masquent des fonctions Python (`id`), du code mort ?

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
| **Des tâches minuscules** (une route) | Un modèle de 9B avec 12k tokens de contexte décroche sur les longues tâches. La qualité de l'interface et du contexte donné à l'agent compte autant que le modèle : *SWE-agent* (Yang et al., NeurIPS 2024) |
| **Des tests écrits avant le code, jamais par le codeur** | <ul><li>Séparer le rédacteur des tests du programmeur améliore le résultat : *AgentCoder* (Huang et al., 2023).</li><li>Les tests communs avec le groupe 1 vont plus loin : aucun agent ne peut « réussir » en modifiant un test, et la comparaison reste juste.</li></ul> |
| **Une boucle de correction limitée** (3 essais) | Une correction guidée par un retour (les erreurs de test) améliore le code : *Reflexion* (Shinn et al., NeurIPS 2023). On la limite pour éviter les boucles sans fin |
| **Des rôles spécialisés** | Le découpage en rôles, comme dans une équipe logicielle : *MetaGPT* (Hong et al., ICLR 2024) et *ChatDev* (Qian et al., ACL 2024) |
| **Un relecteur en plus des tests** | Mesuré lors de l'essai 1 : le code passait 9 tests sur 9 mais contenait 5 défauts, dont 2 bloquants, que les tests ne voyaient pas |
| **Un seul modèle pour les mesures** | Les backends `local` et `kaggle` servent le même fichier GGUF avec le même contexte. Groq sert un autre modèle : ses sessions ne sont pas comparables et restent hors mesures |
| **Une cascade de modèles** (petit puis gros) | On n'appelle le gros modèle que si le petit échoue : *FrugalGPT* (Chen, Zaharia, Zou, 2023). Une tâche escaladée sortirait des mesures (voir la section 9) |
| **Un contexte contrôlé** (pas d'ajout automatique de fichiers) | Mesuré lors de l'essai 1 : l'ajout automatique de `docs/infos.md` a coûté un appel inutile |
| **Raisonnement du modèle désactivé, et vérifié** | <ul><li>Mesuré : sur une tâche simple, le raisonnement épuise les tokens sans produire de code.</li><li>Vérifié le 2026-12-02 : `reasoning_effort` doit être dans `extra_body`, sinon litellm le supprime sans prévenir.</li></ul> |
| **Pas de commande shell, pas de commit, pas de modification du `.gitignore` par un agent** | <ul><li>Sécurité et supervision : tout ce qui sort est validé par un humain.</li><li>Vérifié le 2026-12-02 : sans `gitignore: false`, Aider ajoute `.aider*` au `.gitignore`.</li></ul> |

## 6. Les outils

| Brique | Choix | Remarque |
| :--- | :--- | :--- |
| Modèle de référence | Qwen3.5-9B Q4_K_M, contexte de 12 288 tokens, sur LM Studio (RTX 3070), joint via Tailscale : backend `local` | Secours : le même GGUF servi par Ollama sur Kaggle, backend `kaggle` (`tools/kaggle/serve_qwen.ipynb`) |
| Modèle de développement | Groq, Qwen3 32B : backend `groq` | Seulement pour développer l'orchestrateur, avec `measured: false` |
| Agent de code | Aider 0.86, lancé par `tools/aider/run-aider.ps1` | Le script vérifie que le serveur répond et journalise chaque session |
| Tests | `tests/projet_a/` (60 tests, rapport JUnit) et pytest-cov ; plus tard Schemathesis | Les tests unitaires de l'algorithme sont en Python pur |
| Qualité | ruff, radon, import-linter, vulture et knip (fichiers orphelins), SonarQube Cloud | ruff tourne dans la boucle du codeur |
| Sécurité | bandit, pip-audit, npm audit, gitleaks | En CI |
| Intégration continue | GitHub Actions | Tests, couverture, linters et sécurité à chaque PR |
| Orchestrateur | Un script Python du groupe, **écrit par les agents** | LangGraph et CrewAI sont à comparer dans l'état de l'art |
| Benchmark du modèle | `tools/benchmark/bench_llm.py` | Débit de référence : environ 20 tokens/s |

**Deux réglages corrigés dans `tools/aider/`** le 2026-12-02, après la fusion de la PR #1. La correction est faite en local et **reste à committer**. Elle a été vérifiée avant et après (voir `docs/journal.md`) :
1. Dans `.aider.model.settings.yml`, `reasoning_effort: none` est passé sous `extra_body:`, pour les deux modèles. Placé directement dans `extra_params`, il n'était pas envoyé au serveur.
2. Dans `.aider.conf.yml`, `gitignore: false` a été ajouté.

## 7. Ce qu'on mesure

La référence est la **grille de métriques du groupe 4**, mise en commun avec les autres groupes. L'orchestrateur doit produire ses données lui-même partout où c'est possible, pour limiter la saisie à la main.

| Source | Contenu | Écrit par | État |
| :--- | :--- | :--- | :--- |
| `logs/aider/runs.jsonl` | Une ligne par session Aider : backend, modèle, `measured`, branche, fichiers, durée, code de sortie | `run-aider.ps1` | En place (dans `main`) |
| `logs/aider/<session>/` | Historique du chat, des entrées et des échanges avec le modèle | `run-aider.ps1` | En place (dans `main`) |
| Journal du serveur LM Studio | Tokens réels. Aider sous-estime d'environ 45 %, car il ne compte pas ses résumés cachés | LM Studio | En place |
| `journal/taches.csv` | Une ligne par tâche (colonnes ci-dessous) | L'orchestrateur, complété par le superviseur | En-tête créé |
| Trailers de commit | `IA: genere`, `IA: retouche`, `IA: manuel`, `Corrige: <sha>`, `Run: <id de session>` | Le superviseur | Dès le premier commit |
| `docs/relectures/` | Un fichier par PR, défauts classés par type | Le relecteur, vérifié par un humain | Créé à la première PR |
| `journal/stats.py` | Agrégation du journal, des trailers et de git | À écrire | n/a |
| `docs/retros/sprint-N.md` | Ce qui a marché, ce qui a coincé (avec les chiffres de `stats.py`), ce qu'on change dans l'architecture | Le groupe | Au premier sprint |

**Colonnes de `journal/taches.csv`, et qui les remplit :**

| Colonnes | Source |
| :--- | :--- |
| `date`, `tache`, `route`, `personne`, `estimation_min` | Le superviseur. L'estimation est notée **avant** de lancer l'agent |
| `temps_reel_min`, `temps_revue_min`, `interventions` | Le superviseur. Une intervention = chaque fois qu'il modifie le code ou relance l'agent avec une consigne corrective |
| `duree_agent_s`, `backend`, `modele` | `logs/aider/runs.jsonl` |
| `boucles`, `prompts` | L'orchestrateur (boucles plafonnées à 3) et l'historique Aider de la session |
| `tokens_entree`, `tokens_sortie` | Le journal du serveur LM Studio |
| `tests_ok_premier_run`, `tests_ok_final`, `tests_total` | pytest, après la **première** génération du codeur puis à la fin |
| `succes_sans_intervention` | Oui seulement si la PR est acceptée sans aucune intervention. Repasse à non si la PR est refusée |
| `fichiers_hors_perimetre` | Le diff de la PR, comparé aux fichiers du ticket |
| `hallucinations` | Le relecteur, dans `docs/relectures/` |
| `pr`, `commentaire` | Le superviseur |

**Hygiène de mesure :**
- charger le modèle **avant** de mesurer : le 2026-11-13, le premier appel à froid a pris 27,3 s au lieu de 5,8 s ;
- utiliser le même contexte (12 288) sur `local` et `kaggle` ;
- garder le PC portable branché sur secteur ;
- noter le backend et le modèle dans chaque mesure.

## 8. Ce qui dépend des autres groupes

- **L'authentification du socle (H-003).** Tous les tests du projet A commencent par `POST /auth/login`. Aucune route du projet A ne peut donc passer ses tests avant que le login existe.
- **La validation du contrat et du schéma (H-004, H-005) avec le groupe 1.** Les questions ouvertes du CHANGELOG changent certains tests, par exemple : valider une année avec des heures non couvertes, est-ce un blocage ou un avertissement ?
- **La table `refresh_tokens`.** Le contrat d'auth la suppose (refresh révocable), mais elle n'est ni dans `db/init.sql` ni dans `db/projet_a.sql`.

## 9. Questions ouvertes, à trancher en groupe

1. **Le relecteur** doit-il utiliser le même modèle que le codeur (il relirait son propre travail) ou un modèle différent ? Avec un autre modèle (Groq), la tâche reste-t-elle mesurée, puisque le relecteur n'écrit pas de code ?
2. **Le format d'édition** : `whole` (fiable) ou `diff` (moins de tokens) ? On peut le décider par une mesure.
3. **La cascade** : une tâche escaladée vers un autre modèle sort des mesures. La garde-t-on, et à partir de quand ? Il faut d'abord l'accord du prof.
4. **Qui joue le superviseur ?** Un rôle tournant entre les membres du groupe ?
5. **Qui implémente l'authentification du socle ?** Est-ce un ticket pour notre orchestrateur, ou du code commun aux 4 groupes ?
6. **Le rôle du testeur**, maintenant que les tests d'acceptation sont communs : se limite-t-il aux tests complémentaires et aux tests unitaires de l'algorithme ? Dans quel dossier ?

Question tranchée depuis la v0.1 : **le format des tickets.** C'est une route du contrat par ticket, suivie dans GitHub Projects, avec une PR par ticket.

## 10. Ordre de construction

1. **Valider ce document en groupe**, puis le corriger.
2. ~~Intégrer la branche `yousra`~~ : fait le 2026-12-02 (PR #1). Les deux réglages Aider sont corrigés en local (section 6) ; **reste à les committer**.
3. **Le journal des tâches :** en-tête de `journal/taches.csv` (fait), trailers de commit, puis `journal/stats.py`. Ce sont les agents qui écrivent le script.
4. Le rôle **Codeur**, avec la boucle tests et ruff. C'est presque fait avec Aider et `run-aider.ps1`.
5. Le rôle **Testeur**.
6. Le rôle **Relecteur**, qui écrit dans `docs/relectures/`.
7. Le rôle **Planificateur**.
8. **Premier ticket mesuré : `/departments`**, une fois le login disponible. C'est un CRUD simple, avec 5 tests dédiés en plus des contrôles d'accès. Ensuite, comparer avec l'essai 1.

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
