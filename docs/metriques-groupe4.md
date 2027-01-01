# Grille de métriques : groupe 4 (agentique, projet A)

> **Version 2, du 2026-12-27, à valider en groupe et à mettre en commun.** Elle remplace la première grille, écrite pour l'outillage local de la phase 1. L'agent est maintenant **Claude Code**, avec des sous-agents.
>
> Les mesures de la phase 1 sont dans `docs/phase1-bilan.md`. Elles servent de point de comparaison et ne sont jamais mélangées avec les nouvelles.

La grille a trois parties :
- **Partie A, le socle commun :** les métriques des 4 groupes (document « Métriques »). Les définitions et les sources sont celles du socle. Cette grille précise seulement **comment le groupe 4 les mesure**.
- **Partie B, les métriques propres à l'agentique :** autonomie de l'agent, coût, origine du code, pilotage de l'architecture.
- **Partie C, les métriques propres au projet A :** qualité de l'algorithme de répartition et coopération entre groupes.

**Légende :** ✅ en place · 🔧 à brancher (script ou CI) · 🚀 au déploiement · 📋 manuel

## Notre contexte

| Élément | Groupe 4 |
| :--- | :--- |
| Agent | Claude Code, avec l'abonnement Claude Pro. Le cadrage prévoyait un modèle local : **le prof a accepté ce changement** (signalé le 2026-12-27) |
| Modèle | **Opus 5.5**, un modèle Claude en ligne, fixé par son identifiant exact : `/model claude-opus-5-5`. Le modèle est noté à chaque run |
| Architecture | Orchestrateur (la session Claude Code, Opus 5.5) → codeur (Sonnet 5.5) → relecteur (Opus 5.5) → superviseur humain. 3 boucles de correction au maximum. Le planificateur et le testeur ne seront ajoutés que si une mesure le justifie. Fiches dans `.claude/agents/` (créées le 2026-12-27) |
| Droits de l'agent | Aucun commit, aucun push, aucune installation. Seul un humain commite |
| Coût | L'abonnement (montant à noter), plus un coût en équivalent API pour se comparer au groupe 3 |

## Définitions

- **Une tâche** = une route du contrat `docs/openapi-projet-A.yaml` (ou un écran du front) = un ticket = **une PR**.
- **Un sprint** = l'intervalle de dates du tableau GitHub Projects.
- **Un run mesuré** = une session Claude Code neuve, ouverte pour un seul ticket, avec le modèle de référence `claude-opus-5-5` : l'orchestrateur et ses sous-agents.
  - Une session qui sert à autre chose (documents, questions, ménage) n'est pas mesurée.
  - Un run fait avec un autre modèle est noté, mais il n'entre pas dans les statistiques.
- **Une intervention** = chaque fois que le superviseur modifie le code ou relance l'agent avec une consigne corrective.
- **Une boucle** = une correction que l'agent fait seul après un échec des tests. Une boucle n'est donc pas une intervention.

## Sources des données

| Source | Contenu | État |
| :--- | :--- | :--- |
| Transcript de la session Claude Code (`~/.claude/projects/<projet>/<session>.jsonl`) | Chaque réponse, avec l'heure, le modèle et les tokens. Écrit automatiquement, sur le poste de la personne qui lance le run | ✅ |
| Script d'extraction des transcripts (`journal/mesure.py`, T-MESURE) | Les tokens, les durées et le coût d'une session, sans le texte des échanges | ✅ |
| `journal/taches.csv` | Une ligne par tâche (colonnes ci-dessous) | 🔧 en-tête créé, aucune ligne |
| Trailers de commit | `IA: genere`, `IA: retouche`, `IA: manuel`, `Corrige: <sha>`, `Run: <id de session>` | 🔧 au premier commit de code |
| `tests/projet_a/` | 60 tests d'acceptation communs avec le groupe 1, écrits avant le code | ✅ |
| `docs/relectures/` | Un fichier par PR, défauts classés par type | 🔧 à la première PR |
| `journal/stats.py` | Agrégation du journal, des trailers et de git | 🔧 |
| GitHub Actions | Tests, couverture, linters et sécurité à chaque PR | 🔧 |

### Lire un transcript sans se tromper

Vérifié le 2026-12-27 sur une vraie session :
- **Une même réponse est écrite sur plusieurs lignes, qui répètent ses tokens.** Il faut la compter une seule fois, avec son identifiant (`message.id`). Sur cette session, additionner toutes les lignes donne 1 798 658 tokens de sortie, au lieu de 603 936 : trois fois trop.
- **Les lignes de type `user` ne sont pas toutes des prompts.** Sur 400 lignes, 303 sont des résultats d'outils. Il ne faut compter que les messages écrits par un humain.
- **Claude Code calcule lui-même un coût en dollars** (lignes `cost-state`, champ `totalCostUSD`). Ces lignes ne sont pas écrites à chaque réponse : il faut prendre la dernière et vérifier qu'elle couvre tout le run.
  - **Complété le 2027-01-02 :** le transcript de T-04 n'a **aucune** ligne `cost-state`. `journal/mesure.py` calcule donc le coût avec le tarif de l'API (Opus 5.5 : 4 $ / 20 $ par million de tokens d'entrée / de sortie, lecture du cache 0,20 $, écriture du cache 2 × l'entrée pour 1 h, 1,25 × pour 5 min ; Sonnet 5.5 : moitié prix). Vérifié sur une session qui a une ligne `cost-state` : même coût au centième de centime. Les tokens de réflexion sont compris dans les tokens de sortie.
  - Sur T-04, additionner toutes les lignes donne 104 091 tokens de sortie au lieu de 40 969 : 2,5 fois trop.
- **Les sous-agents ont leurs propres fichiers :** `~/.claude/projects/<projet>/<session>/subagents/agent-<id>.jsonl` (documentation de Claude Code, lue le 2026-12-27). Il faut les additionner à la session principale. Claude Code les efface au bout de 30 jours par défaut.
- **Le transcript n'est jamais copié tel quel dans le dépôt.** Il peut contenir des informations personnelles.

### Règle des trailers

- **Ils sont obligatoires sur les commits de code du projet A.** Sans eux, on ne peut pas mesurer la part du code écrite par l'IA (B3).
- **Ils ne sont pas demandés** sur les commits de documents et sur les fusions.
- **Une retouche humaine se fait dans un commit séparé**, avec `IA: retouche`.
- **Le code venu du dépôt commun n'est pas compté.** Nous ne l'avons pas produit.

### Colonnes de `journal/taches.csv`

`date, tache, route, personne, estimation_min, temps_reel_min, temps_revue_min, duree_agent_s, boucles, prompts, interventions, tokens_entree, tokens_cache, tokens_sortie, cout_equiv_usd, session, modele, sous_agents, modele_sous_agents, tests_ok_premier_run, tests_ok_final, tests_total, succes_sans_intervention, fichiers_hors_perimetre, hallucinations, pr, commentaire`

Ce qui change par rapport à la première version :
- **`backend` est retirée.** Il n'y a plus qu'un seul service.
- **`session` est ajoutée :** l'identifiant de la session, le même que dans le trailer `Run:`.
- **`tokens_cache` est ajoutée :** les tokens relus depuis le cache (`cache_read_input_tokens`). `tokens_entree` contient les autres tokens d'entrée (`input_tokens` + `cache_creation_input_tokens`).
- **`cout_equiv_usd`, `sous_agents` et `modele_sous_agents` sont ajoutées**, comme dans la grille du groupe 3.

---

## Partie A : socle commun aux 4 groupes

### A1. Temps

| Métrique | Mesure au groupe 4 | État |
| :--- | :--- | :--- |
| Temps de code total | Somme de `temps_reel_min` | 🔧 |
| Temps passé / temps estimé | `temps_reel_min` / `estimation_min`. L'estimation est notée **avant** de lancer l'agent | 🔧 |
| Temps de complétion par tâche | `temps_reel_min` : début de la tâche → ouverture de la PR | 🔧 |
| Temps de récupération après échec | Ouverture → fermeture des issues étiquetées `incident` | 🚀 |
| Temps de debug | Issue étiquetée `bug` → merge de la PR étiquetée `fix`. Le trailer `Corrige:` relie le correctif au commit fautif | 🔧 |
| Temps de génération IA | Premier prompt (heure du transcript) → merge de la PR | 🔧 |
| Productivité | Routes du contrat qui passent tous leurs tests / somme de `temps_reel_min` | 🔧 |

### A2. Mesures quantitatives

**Volume et activité**

| Métrique | Mesure au groupe 4 | État |
| :--- | :--- | :--- |
| Nombre de lignes de code | `git` via `stats.py`, par origine (trailers) | 🔧 |
| Nombre de commits par sprint | `git log` découpé par les dates de sprint | 🔧 |
| Nombre de PR mergées par sprint | API GitHub | 🔧 |
| Taille des PR (lignes ajoutées + supprimées) | API GitHub | 🔧 |
| Fichiers source, fichiers par module, profondeur d'arborescence | Script sur `backend/` et `frontend/src/` | 🔧 |
| Fichiers orphelins | Analyse des imports (Python : `vulture` ; TypeScript : `knip`) | 🔧 |

**Tests et intégration continue**

| Métrique | Mesure au groupe 4 | État |
| :--- | :--- | :--- |
| Nombre de tests unitaires / d'intégration | `pytest --collect-only`. Intégration : `tests/projet_a/` (60). Unitaires : l'algorithme en Python pur (aucun pour l'instant) | ✅ |
| Taux de couverture | `pytest-cov` en CI | 🔧 |
| Tests qui passent du premier coup | `tests_ok_premier_run` / `tests_total`, après la **première** génération du codeur, avant toute boucle | 🔧 |
| Taux de passage des tests au final | Dernier run CI avant merge | 🔧 |
| Taux d'échec CI initial | Premier run CI de chaque PR | 🔧 |

**Attention aux faux positifs :** avant tout code du projet A, 4 tests sur 60 passent déjà. Ils attendent un 404 et l'obtiennent parce que la route n'existe pas. Le point de départ est donc 0 route, pas 4 tests réussis (voir `docs/journal.md`, 2026-12-04).

**Revue et acceptation**

| Métrique | Mesure au groupe 4 | État |
| :--- | :--- | :--- |
| Taux de première soumission acceptée | PR mergées sans revue « changes requested » | 🔧 |
| Taux de rejet de PR | PR fermées sans merge | 🔧 |
| Nombre de PR rejetées ou avec retours | PR avec au moins une revue « changes requested » | 🔧 |
| Churn de reprise post-merge | Lignes modifiées après le merge sur les fichiers de la PR. Côté IA, voir B3 | 🔧 |

**Défauts, sécurité, documentation**

| Métrique | Mesure au groupe 4 | État |
| :--- | :--- | :--- |
| Taux de bugs en production | Issues `bug` ouvertes après déploiement | 🚀 |
| Vulnérabilités par 1 000 LOC | `bandit` + SonarQube (code) ; `pip-audit` et `npm audit` (dépendances) | 🔧 |
| Nombre de secrets exposés | `gitleaks` sur tout l'historique git, en CI | 🔧 |
| Taux de dépendances ajoutées | Diff de `requirements.txt` et `package.json` par PR | 🔧 |
| Taux de documentation produite | PR qui touchent `docs/` ou un README ; densité de commentaires (SonarQube) | 🔧 |

**Usage de l'IA**

| Métrique | Mesure au groupe 4 | État |
| :--- | :--- | :--- |
| Nombre de prompts par fonctionnalité | `prompts` : messages écrits par un humain dans le transcript, sans les résultats d'outils | 🔧 |
| Nombre d'itérations generate → fix par tâche | `boucles` (plafonnées à 3) | 🔧 |
| Nombre d'interventions humaines par tâche | `interventions`, comptées par le superviseur | 🔧 |

### A3. Dette technique (méthode SQALE, SonarQube)

SonarQube Cloud, branché sur GitHub. SonarQube for IDE sert à chaque membre dans VS Code, mais il ne calcule pas les indices SQALE.

| Métrique | Mesure au groupe 4 | État |
| :--- | :--- | :--- |
| SQALE index (minutes de remédiation) | SonarQube Cloud | 🔧 |
| SQALE debt ratio | SonarQube Cloud | 🔧 |
| SQALE rating (A à E) | SonarQube Cloud | 🔧 |
| Reliability rating (bugs) et Security rating (vulnérabilités) | SonarQube Cloud. On relève les deux, comme le groupe 3 | 🔧 |
| Duplication de code | SonarQube Cloud | 🔧 |
| Compréhensibilité : complexité cognitive, densité de commentaires | SonarQube Cloud | 🔧 |

SQALE ne mesure pas la dette d'architecture : le respect des couches est vérifié à part (B4).

### A4. Qualitatif social et psychologique 📋

Questionnaire commun aux 4 groupes, rempli **par chaque membre en fin de sprint** (formulaire en ligne, réponses exportées dans `journal/questionnaire.csv`) :
- **Plaisir** à la réalisation du projet (échelle de 7 points).
- **Estime de soi :** échelle de Rosenberg adaptée (10 items notés de 1 à 4, items inversés : 5 − réponse ; 10-24 faible, 25-35 classique, 36-40 élevée).
- **Confiance dans le code :** « Je comprends le code que l'IA ou moi avons produit. »
- **Apprentissage :** « Je me sens progresser techniquement », « L'IA m'empêche d'apprendre », « L'IA m'aide à apprendre ».
- **Collaboration d'équipe :** facilité à relire le code des autres, répartition du travail perçue comme équitable.
- **Relation à l'IA :** « L'IA me fait gagner du temps », « L'IA génère du code que je ne comprends pas », « Je me sens superviseur plutôt que développeur ».

---

## Partie B : métriques propres à l'agentique

### B1. Autonomie de l'agent

| Métrique | Source | État |
| :--- | :--- | :--- |
| Taux de réussite sans intervention : tâches menées à une PR acceptée sans aucune intervention humaine | `succes_sans_intervention`. Repasse à non si la PR est refusée | 🔧 |
| Temps où l'agent travaille seul / temps total de la tâche | `duree_agent_s` (transcript) / `temps_reel_min` × 60 | 🔧 |
| Temps de mise en place, de revue et de correction du code IA par l'humain | `temps_revue_min` | 🔧 |
| Boucles qui atteignent le plafond (3) sans succès | `boucles` = 3 et tests encore en échec | 🔧 |
| Sorties de périmètre : fichiers modifiés sans être demandés | `fichiers_hors_perimetre` (diff de la PR comparé aux fichiers du ticket) | 🔧 |
| Hallucinations : fonction, module ou route qui n'existe pas, code faux mais plausible | `hallucinations`, relevées par le relecteur et vérifiées par un humain | 📋 |

### B2. Coût de l'agent

| Métrique | Source | État |
| :--- | :--- | :--- |
| Tokens d'entrée, de cache et de sortie, par tâche et par fonctionnalité | Transcript, chaque réponse comptée une seule fois | 🔧 |
| Durée de travail de l'agent | Heures du transcript | 🔧 |
| Coût en équivalent API, par tâche (pour comparer au groupe 3) | `cout_equiv_usd`, calculé par Claude Code. À titre indicatif : ce n'est pas la somme payée | 🔧 |
| Coût réel | Prix de l'abonnement, par personne et par mois | 📋 |
| Usage des sous-agents : nombre, modèle, part des tokens | `sous_agents`, `modele_sous_agents` | 🔧 |
| Indisponibilités : runs interrompus par la limite d'usage de l'abonnement ou une panne du service | Note dans `commentaire` | 📋 |
| Coût fixe de l'architecture agentique : temps passé sur les sous-agents, leurs consignes et les permissions | Tâches étiquetées `infra-agent` dans `taches.csv` | 🔧 |

### B3. Origine et devenir du code généré

| Métrique | Source | État |
| :--- | :--- | :--- |
| Commits et lignes par origine (généré, retouché, manuel) | Trailers `IA:` → `stats.py` | 🔧 |
| Taux de retouche : lignes retouchées / lignes générées | Trailers `IA:` → `stats.py` | 🔧 |
| Code IA modifié ou supprimé : part des lignes générées qui ne sont plus dans `HEAD` | `git blame` → `stats.py` | 🔧 |
| Bugs par origine, pour 1 000 lignes | Trailer `Corrige:` → `stats.py`. À lire avec prudence : il y aura peu de code manuel pour comparer | 🔧 |
| Dette du code IA par rapport au code manuel | **À confirmer.** Le groupe 3 signale que SonarQube ne filtre pas par commit | 🔧 |
| Défauts invisibles aux tests, trouvés en relecture (exemples : `docs/phase1-bilan.md`, section 4.4) | `docs/relectures/` : un fichier par PR, défauts classés par type | 📋 |

### B4. Pilotage de l'architecture agentique

| Métrique | Source | État |
| :--- | :--- | :--- |
| Respect des conventions : imports interdits entre couches | `import-linter` | 🔧 |
| Respect des conventions : fichiers > 600 lignes, fonctions de complexité > 10 | `radon` | 🔧 |
| Respect du style | `ruff` (nombre d'erreurs avant et après la relecture) | 🔧 |
| Évolution de l'architecture : consignes, outils et modèle de chaque sous-agent, plafond de boucles, avec leur raison | `git log` sur `.claude/agents/` + rétrospectives | 📋 |

---

## Partie C : métriques propres au projet A

| Métrique | Source | État |
| :--- | :--- | :--- |
| Qualité de l'algorithme : contraintes dures violées (volume d'UE dépassé, doit valoir 0) | `assignment_runs` + vérification des affectations produites | 🔧 |
| Heures non couvertes après génération | `assignment_runs.uncovered_hours` | 🔧 |
| Vœux satisfaits (pondérés par priorité) et enseignants en sur-service | Script de benchmark sur un jeu de données fixe | 🔧 |
| Temps d'exécution selon la taille des données (10, 100, 1 000 volumes) | `assignment_runs.duration_ms` | 🔧 |
| Historique des versions de l'algorithme (glouton, flot à coût minimum, recuit simulé) | `assignment_runs.algorithm_version` + `docs/algo/` | 🔧 |
| Coopération : délai de validation et taux d'acceptation des propositions | `CHANGELOG.md` (proposé → validé) | 📋 |

## Points à trancher

**Réglés le 2026-12-27**
- **L'accord du prof** sur Claude Code est obtenu.
- **Le modèle de référence est Opus 5.5**, fixé par son identifiant exact (`claude-opus-5-5`). Le raccourci `/model opus` ne suffit pas : ce jour-là, il donnait Opus 5.6. Un raccourci peut changer de modèle au milieu des mesures.

**Avec les autres groupes**
1. **La définition du run mesuré**, qui parlait d'un modèle local.
2. **Les colonnes de tokens et de coût, avec le groupe 3**, pour compter pareil. Son script `tokens.py` pourrait servir aux deux groupes.
3. **Le temps de génération IA.** Le groupe 3 le considère comme un doublon du temps de complétion. On le garde tant que les 4 groupes n'ont pas décidé.

## Comment améliorer

Une rétrospective courte par sprint dans `docs/retros/sprint-N.md` :
- ce qui a marché ;
- ce qui a coincé, avec les chiffres du sprint (`python journal/stats.py`) ;
- ce qu'on change dans l'architecture agentique (consignes des rôles, modèle, conventions).

Les rétrospectives servent de matière première pour la partie « recul » du rapport.

## Sources

Celles du document commun « Métriques ». Correction à y faire : *How Bad Can It Git?* (Meli, McNiece et Reaves) est paru à **NDSS 2019**, pas 2023.
