# Phase 1 : ce qui a été fait avec l'outillage local

> **Notes pour le rapport.** Ce fichier regroupe ce que le groupe 4 a fait, mesuré et appris pendant la phase 1, du 2026-11-12 au 2026-12-02, avec un modèle local et un agent de code open source.
>
> La phase 1 est arrêtée depuis le 2026-12-04 : Claude Code orchestre maintenant des sous-agents (voir `docs/architecture-agentique.md`). L'outillage de la phase 1 a été retiré du dépôt. Ce fichier est le seul endroit qui en garde la trace : il est **figé**, on ne le met plus à jour.
>
> Les fichiers d'origine restent dans l'historique git (section 8).

## 1. En bref

- **Ce qu'on a monté :** un modèle local de 9 milliards de paramètres (Qwen3.5-9B) servi par LM Studio sur un portable avec une RTX 3070, et un agent de code en ligne de commande (Aider) pour écrire le code.
- **Ce qui a marché :** l'installation, un benchmark de 3 petites tâches (9 réussites sur 9), et un premier essai où l'agent a fait passer 9 tests sur 9 sans intervention.
- **Ce qui a coincé :**
  - le code qui passait les tests contenait des défauts que les tests ne voyaient pas ;
  - sur deux runs de la même consigne, un seul a modifié le code, et celui-là ne respectait pas la consigne ;
  - un run s'est terminé sans erreur alors qu'il n'avait rien modifié ;
  - les tokens affichés par l'agent étaient sous-estimés de 30 à 45 %.
- **Pourquoi on a arrêté :** le serveur local ne démarre plus sur le poste de référence depuis le 2026-12-02, et le modèle de 9B a montré ses limites (section 7).
- **Ce qu'on en garde :** les règles de l'architecture actuelle viennent de ces mesures (section 5).

## 2. L'outillage

| Élément | Choix | Détail |
| :--- | :--- | :--- |
| Machine | Portable d'El Mehdi | RTX 3070 Laptop (8 Go de VRAM), 16 Go de RAM, Windows 11 |
| Serveur de modèle | LM Studio | API compatible OpenAI sur `http://localhost:1234/v1` |
| Modèle | `qwen/qwen3.5-9b` | GGUF Q4_K_M, contexte de 12 288 tokens, 6,2 Go de VRAM sur 8 |
| Agent de code | Aider 0.86.2 | Installé avec `aider-install`, dans un environnement isolé (Python 3.12). Format d'édition « whole » : le modèle renvoie le fichier entier |
| Réglages de l'agent | Config commune dans `tools/aider/` | Raisonnement désactivé, aucun commit, aucune modification du `.gitignore`, aucune commande shell proposée par le modèle, journaux dans `logs/aider/` |
| Lanceur | `tools/aider/run-aider.ps1`, écrit par Yousra | Il choisit le backend et écrit une ligne par run dans `logs/aider/runs.jsonl` |
| Benchmark | `tools/benchmark/bench_llm.py`, écrit par El Mehdi | 3 tâches du projet A, avec des tests cachés. Seule la bibliothèque standard de Python est utilisée |

**L'accès au modèle pour les membres sans carte graphique** (mis en place par Yousra, commit `925c2f3` du 2026-11-20) :

| Backend | Comment | Rôle |
| :--- | :--- | :--- |
| `local` | La RTX 3070, jointe à distance par Tailscale | Le modèle de référence pour les mesures |
| `kaggle` | Le notebook `tools/kaggle/serve_qwen.ipynb` sert le même GGUF, avec le même contexte, depuis Kaggle, à travers un tunnel | Le secours si la RTX 3070 est indisponible, pour que les mesures restent comparables |
| `groq` | Qwen3 32B, par l'API de Groq | Seulement pour développer l'orchestrateur. Exclu des mesures (`measured: false`), car c'est un autre modèle |

Aucun run mesuré n'a été noté dans le journal sur `kaggle` ni sur `groq`. _À compléter par Yousra si des essais ont eu lieu._

## 3. Chronologie

| Date | Qui | Quoi |
| :--- | :--- | :--- |
| 2026-11-12 | El Mehdi | Installation de LM Studio et du modèle. Écriture du benchmark, première exécution. Installation de l'agent de code. Essai 1 : l'agent écrit les routes `/academic-years` |
| 2026-11-13 | El Mehdi | Deux exécutions du benchmark, à froid et à chaud. Préparation d'une démo |
| 2026-11-20 | Yousra | Outillage commun de l'agent, lanceur avec trois backends, notebook Kaggle (commit `925c2f3`, fusionné dans `main` le 2026-12-02) |
| 2026-12-02 | _à compléter_ | Vérification des réglages de l'agent, deux corrections (commit `feee459`). Démo : deux runs de la même consigne |
| 2026-12-02, 17 h 25 | n/a | L'application de LM Studio est désinstallée par une mise à jour automatique qui échoue |
| 2026-12-04 | El Mehdi et Yousra | Arrêt de la phase 1, passage à Claude Code, retrait de l'outillage du dépôt |

## 4. Mesures

### 4.1 Benchmark du modèle (2026-11-12)

**Méthode.** Trois tâches du projet A, une fonction chacune : `palindrome`, `hetd` et `service_balance`. Le code généré est exécuté dans un dossier temporaire, avec un délai maximal, contre des tests cachés écrits à l'avance. Le taux de réussite au premier essai suit la méthode pass@1 de HumanEval (Chen et al., 2021). Raisonnement désactivé, 3 essais par tâche.

| Tâche | Réussites | Durée des 3 essais | Tokens générés |
| :--- | :--- | :--- | :--- |
| `palindrome` | 3 sur 3 | 6,2 s, 8,7 s, 9,2 s | 78, 143, 161 |
| `hetd` | 3 sur 3 | 8,5 s, 8,7 s, 8,1 s | 148, 145, 125 |
| `service_balance` | 3 sur 3 | 12,3 s, 12,2 s, 11,7 s | 233, 233, 220 |

- **Total : 9 réussites sur 9**, 9,5 s par tâche en moyenne, entre 12,7 et 19,1 tokens par seconde.
- **Limite :** les 3 tâches sont simples. Le 9 sur 9 prouve que l'installation marche, pas que le modèle sait travailler comme un agent.

Source : `tools/benchmark/results/bench_20261112_204004.csv`.

### 4.2 Le raisonnement du modèle

- Qwen3.5 raisonne par défaut. Avec ce réglage, sur une tâche triviale : **1 447 tokens de réflexion, 70 s, et aucun code produit** (limite de tokens atteinte).
- Seul le paramètre `"reasoning_effort": "none"` désactive ce mode par l'API. Les méthodes `/no_think` et `chat_template_kwargs` sont ignorées.
- Décision prise : raisonnement désactivé par défaut. Il restait à le mesurer sur des tâches difficiles.

### 4.3 À froid et à chaud (2026-11-13)

Un essai par tâche, raisonnement désactivé, 3 réussites sur 3 à chaque exécution.

| Exécution | VRAM utilisée au départ | `palindrome` | `hetd` | `service_balance` |
| :--- | :--- | :--- | :--- | :--- |
| 16 h 08, modèle non chargé | 172 Mo | 27,3 s (6 tokens/s) | 8,3 s | 12,4 s |
| 16 h 13, modèle déjà chargé | 6 270 Mo | 5,8 s (14 tokens/s) | 7,9 s | 11,4 s |

- **Le premier appel à froid coûte environ 21 s de plus**, le temps de charger le modèle.
- LM Studio décharge le modèle quand il n'est pas utilisé. D'où la règle : charger le modèle avant de mesurer, sinon les durées ne sont pas comparables.
- Le 2026-12-02, le préchargement (`lms load qwen/qwen3.5-9b --context-length 12288`) a pris 20,4 s, puis un appel de chauffe a répondu en 0,8 s.

Sources : `tools/benchmark/results/bench_20261113_160858.csv` et `bench_20261113_161336.csv`.

### 4.4 Essai 1 : l'agent écrit les routes `/academic-years` (2026-11-12)

**Protocole.**
1. Les 9 tests d'acceptation sont écrits **avant** le code, à partir de la spec. Ils sont vérifiés avec une implémentation de référence : 9 sur 9.
2. L'agent reçoit la consigne, voit les tests sans pouvoir les modifier, et les relance après chaque modification.
3. Aucune intervention humaine pendant l'exécution.

| Métrique | Valeur |
| :--- | :--- |
| Tests au départ | 1 sur 9 (le test du 404 passait par hasard, la route n'existant pas) |
| **Tests à la fin** | **9 sur 9**, confirmé par une exécution indépendante |
| Durée totale | 184 s, démarrage de l'agent et tests compris, dont 27 s de rechargement du modèle |
| Appels au modèle (journal du serveur) | 4 : 2 pour coder, dont 1 inutile, et 2 résumés de conversation cachés, identiques entre eux |
| Tokens (journal du serveur, la référence) | Environ 11,7k envoyés et 2,55k reçus |
| Tokens affichés par l'agent | 6,4k envoyés et 1,75k reçus : **sous-estimés de 45 % et de 30 %**, car les résumés ne sont pas comptés |
| Vitesse | Environ 21 tokens/s en génération |
| Cycles de correction après un échec des tests | 0 : les tests sont passés dès la première modification |
| Interventions humaines | 0 |
| Lignes modifiées | `backend/main.py` : +50, -1 |
| Commits faits par l'agent | 0 |

**Ce que la relecture a trouvé, et que les tests n'ont pas vu.** L'architecture v0.2 résumait cette liste en « 5 défauts, dont 2 bloquants ».
1. **Des dates déclarées en `str` au lieu de `date`.** L'agent analyse les dates à la main au lieu de laisser Pydantic le faire. Il accepte aussi des dates avec heure, et renvoie un format d'erreur 422 différent de celui de FastAPI.
2. **Un problème de concurrence.** Il vérifie que le label n'existe pas avec un `SELECT`, puis fait l'`INSERT`. Si deux requêtes arrivent en même temps, la seconde provoque une erreur 500 au lieu de 409. Il fallait intercepter `psycopg.errors.UniqueViolation`.
3. **Une consigne non respectée.** On lui demandait d'utiliser `query()`, et il a dupliqué le code de connexion pour l'`INSERT`.
4. **Des petits défauts.** Un import placé dans une fonction, un paramètre nommé `id` qui masque une fonction Python, des espaces en trop, et pas de `response_model`, donc pas de schéma de réponse dans la doc OpenAPI.

**Autres constats de l'essai 1.**
- L'agent ajoute tout seul au contexte les fichiers cités dans le code (ici `docs/infos.md`, cité dans un commentaire). Ça a coûté un appel de plus.
- L'essai est **hors protocole** : sa route n'est pas dans le contrat commun et il n'y a pas eu de PR. Il a servi à mesurer l'agent. Le code a été annulé le 2026-12-02, et gardé à part dans `logs/aider/essai1_code.patch`.

### 4.5 Vérification des réglages de l'agent (2026-12-02)

**Protocole.** Un faux serveur local enregistre le corps des requêtes. L'agent est lancé avec la config fusionnée, puis avec la config corrigée. Le vrai modèle n'est jamais appelé.

| Point vérifié | Config fusionnée | Config corrigée |
| :--- | :--- | :--- |
| `reasoning_effort: none` envoyé au serveur | **Non** : la bibliothèque litellm le supprime sans prévenir | Oui, une fois placé sous `extra_body` |
| `.gitignore` modifié par l'agent | **Oui** : il y ajoute `.aider*` | Non, avec `gitignore: false` (empreinte SHA-1 identique avant et après) |

- **Conséquence sans la correction :** le modèle raisonne à chaque run (voir 4.2), et chaque run compte un fichier modifié hors périmètre.
- La correction tient en deux lignes (commit `feee459`).

### 4.6 Démo du 2026-12-02 : deux runs de la même consigne

La consigne est gardée dans `tools/prompts/demo_departments.txt` : deux routes en lecture, `GET /departments` et `GET /departments/{id}`, avec un 404 au format du contrat.

| | Run 1 (14 h 16) | Run 2 (14 h 21) |
| :--- | :--- | :--- |
| Durée | 72,8 s | 46,2 s |
| Code de sortie | 0 | 0 |
| Code modifié | **Non** | Oui, les deux routes répondent |
| Consigne respectée | Le code généré était conforme, mais il a été perdu | **Non** |

**Run 1 : du code correct, mais perdu.**
- Appel 1 (2,4k tokens envoyés, 520 reçus) : le modèle renvoie un `main.py` complet et correct.
- En recopiant le fichier, il recopie aussi la docstring, qui cite `docs/infos.md`. L'agent demande alors « Add file to the chat? », et la réponse par défaut est oui.
- Dans ce cas, l'agent renvoie le modèle au travail **avant** d'enregistrer les modifications (`base_coder.py`, lignes 1561 à 1585).
- Appel 2 (4,1k envoyés, 177 reçus) : le modèle répond qu'il n'y a rien à changer. La modification est perdue.

**Run 2 : appliqué, mais non conforme.** La réponse à la question a été non.
- Le 404 utilise `HTTPException(detail={...})`, qui produit `{"detail": {...}}`. Le contrat attend `{code, message, details}` à la racine, et la consigne demandait explicitement `JSONResponse`.
- `JSONResponse` est importé sans être utilisé.
- Les imports ont été réordonnés sans raison, ce qui fait du bruit dans le diff.

Après la démo, tout a été remis à zéro : `git restore backend/main.py`, suppression des deux départements de test, séquence remise à 1.

## 5. Enseignements gardés pour la suite

| Enseignement | Mesure d'origine | Ce que ça a donné dans l'architecture actuelle |
| :--- | :--- | :--- |
| **Les tests ne suffisent pas** | Essai 1 : 9 tests sur 9, mais des défauts que les tests ne voyaient pas (4.4) | Un rôle de relecteur, avec une checklist tirée de ces défauts, et ruff dans la boucle |
| **« Terminé » ne prouve rien** | Run 1 de la démo : code de sortie 0, aucune modification (4.6) | La réussite se juge avec les tests et le diff |
| **Un seul run ne suffit pas pour juger** | Deux runs de la même consigne, deux résultats différents (4.6) | Plusieurs runs par tâche, et des tests qui vérifient le format d'erreur |
| **Le contexte doit être contrôlé** | Un fichier ajouté automatiquement a coûté un appel (4.4), puis une modification (4.6) | Chaque sous-agent part d'un contexte vide et ne reçoit que son entrée |
| **Les tokens se mesurent à la source** | L'affichage de l'agent sous-estimait de 30 à 45 % (4.4) | Les tokens sont lus dans le transcript de la session, pas dans un affichage |
| **L'hygiène de mesure compte** | 21 s d'écart entre un appel à froid et un appel à chaud (4.3) | Une session neuve par ticket, et le modèle noté à chaque run |
| **Les réglages se vérifient** | Un paramètre supprimé en silence par une bibliothèque (4.5) | On contrôle ce qui est réellement envoyé avant de mesurer |
| **La spec d'abord** | Les détails de l'essai 1 avaient été choisis par le groupe 4 seul | Spec validée, puis tests tirés de la spec, puis l'agent |

## 6. Décisions de la phase 1 et alternatives écartées

| Date | Décision | Justification | Alternatives écartées ou à étudier |
| :--- | :--- | :--- | :--- |
| 2026-11-12 | Ne pas utiliser Ruflo | Il est pensé pour Claude Code, qui demande un abonnement payant. Le cadrage demande de *concevoir* notre propre architecture | n/a |
| 2026-11-12 | Un orchestrateur conçu par le groupe et écrit par les agents | Le cadrage exige de « concevoir, utiliser et superviser ». On garde le contrôle sur ce qu'on mesure | Ruflo, CrewAI, LangGraph : à comparer dans l'état de l'art |
| 2026-11-12 | Modèle local sur la RTX 3070 (LM Studio + Qwen3.5-9B) | Gratuit, disponible tout de suite, outil conseillé par le prof, et meilleure machine du groupe | Le 27B du prof ne tient pas dans 8 Go. Le MoE de 30B ne marche pas avec 16 Go de RAM |
| 2026-11-12 | Pas d'Oracle VPS gratuit pour faire tourner le modèle | 2 cœurs ARM et 12 Go de RAM, sans GPU | Possible plus tard pour héberger l'application déployée |
| 2026-11-12 | Options cloud gardées en réserve, pour une cascade de modèles (FrugalGPT) | Modal (30 $ par mois, les meilleures performances), Kaggle (environ 30 h par semaine), API gratuites (Groq, Gemini) | Location de GPU chez RunPod (payante) |
| 2026-11-12 | Aider comme agent de code, piloté par notre orchestrateur | Il fonctionne avec les petits modèles locaux, se pilote en ligne de commande, journalise tout, et il est open source | Bionic (interface graphique, fermé), OpenHands (lourd), Cline (gros prompts) |
| 2026-11-12 | Format d'édition « whole » pour le modèle de 9B | Le plus fiable pour un petit modèle | « diff » : à comparer en mesurant le taux d'erreurs |
| 2026-11-12 | Raisonnement désactivé par défaut | Mesuré : sur une tâche simple, le raisonnement épuise les tokens sans produire de code | À mesurer aussi sur des tâches difficiles |
| 2026-11-20 | Le modèle de référence est servi par la RTX 3070 et joint par Tailscale (backend `local`) | Une seule machine du groupe a un GPU NVIDIA. L'agent tourne sur n'importe quel portable | VPS Oracle (pas de GPU) |
| 2026-11-20 | Kaggle en secours, avec le même GGUF et le même contexte | Les mesures restent comparables si la RTX 3070 est indisponible | Modal (payant au-delà du crédit) |
| 2026-11-20 | Groq (Qwen3 32B) seulement pour développer l'orchestrateur, exclu des mesures | C'est un autre modèle : ses mesures ne seraient pas comparables | Mesurer aussi sur Groq |
| _à dater_ (grille de métriques) | Coût de 0 € : on mesure les tokens, le temps de génération et le débit | Le modèle est local et gratuit | n/a |
| 2026-12-02 | L'essai 1 reste hors protocole : pas de ligne dans `journal/taches.csv` | Sa route n'est pas dans le contrat, et il n'y a pas eu de PR | Le compter comme première tâche |

La décision du 2026-12-04 (Claude Code orchestre des sous-agents) remplace toutes ces lignes. Elle remplace aussi l'orchestrateur écrit par le groupe : ce que le groupe conçoit maintenant, ce sont les sous-agents.

## 7. Pourquoi la phase 1 s'est arrêtée

- **Le serveur local ne démarre plus sur le poste de référence.** L'application de bureau de LM Studio (Bionic) a été désinstallée le 2026-12-02 à 17 h 25 par une mise à jour automatique qui a échoué. Depuis, la commande `lms` ne trouve plus d'installation valide. Le fichier du modèle est toujours sur le disque.
- **Le modèle de 9B a montré ses limites :** voir la section 5. Avec un contexte de 12 288 tokens, les tâches devaient rester minuscules.
- **La justification de la décision est à compléter par le groupe**, dans `docs/journal.md` (entrée du 2026-12-04).
- **Les mesures de la phase 1 ne sont pas comparables avec les suivantes :** ce n'est ni le même modèle ni le même outil. Elles servent de point de comparaison, sans être mélangées dans une même statistique.

## 8. Ce qui a été retiré du dépôt, et où le retrouver

| Chemin | Contenu | Auteur |
| :--- | :--- | :--- |
| `tools/aider/` | La config de l'agent, le lanceur `run-aider.ps1`, le README et les consignes | Yousra, puis El Mehdi pour les corrections et les consignes |
| `logs/aider/` | `runs.jsonl`, les deux sessions de démo, le journal de l'essai 1 et `essai1_code.patch` | Produits par les runs |
| `tools/kaggle/serve_qwen.ipynb` | Le notebook de secours sur Kaggle | Yousra |
| `tools/benchmark/` | `bench_llm.py` et les 3 fichiers de résultats | El Mehdi |
| `docs/journal.md`, version détaillée | Les entrées complètes de la phase 1 | El Mehdi |
| `docs/architecture-agentique.md`, v0.2 | L'architecture pensée pour le modèle local | El Mehdi |

Tout est dans le commit `b092936` de la branche `mehdi_dev`. Pour relire un fichier ou le récupérer :

```
git show b092936:docs/journal.md
git restore --source=b092936 -- tools/benchmark
```

**Attention :** tant que `mehdi_dev` n'est pas fusionnée dans `main`, il ne faut pas supprimer cette branche. Sinon ces fichiers ne seront plus accessibles.
