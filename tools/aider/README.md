# Aider — accès au modèle sans GPU NVIDIA

Aider est un simple client : il tourne sur n'importe quel laptop. Seul le **serveur de modèle**
a besoin d'un GPU. On choisit le serveur avec `-Backend` :

| Backend | Où tourne le modèle | Modèle | Usage |
|---|---|---|---|
| `local` | LM Studio sur la machine RTX 3070 d'un membre, via **Tailscale** | Qwen 3.5 9B Q4_K_M | **Runs mesurés** (référence) |
| `kaggle` | Ollama sur un GPU Kaggle, via tunnel cloudflared | Qwen 3.5 9B Q4_K_M (même GGUF) | Runs mesurés si la machine RTX est indisponible |
| `groq` | API Groq (gratuite, limitée en débit) | Qwen3 32B (**différent**) | Développement de l'orchestrateur **uniquement** |

> Décision d'équipe à consigner dans `docs/journal.md` : seuls `local` et `kaggle` produisent des mesures,
> car ils utilisent le même modèle. Chaque session est tracée dans `logs/aider/runs.jsonl`
> avec le backend et le champ `measured`.

## 0. Une fois par membre

1. Installer Aider (accord de l'équipe requis) : `python -m pip install aider-install && aider-install`
2. Copier `tools/aider/.env.example` en `tools/aider/.env` (ignoré par git) et le compléter.

## 1. Backend `local` (Tailscale)

**Sur la machine RTX 3070 (une fois) :**
1. Installer Tailscale et se connecter au réseau de l'équipe (https://tailscale.com, gratuit jusqu'à 3 utilisateurs ; au-delà, partager la machine avec *Share*).
2. LM Studio > *Developer* > charger `qwen/qwen3.5-9b`, contexte **12 288**, puis activer **Serve on Local Network** (port 1234).
3. `tailscale ip -4` donne l'adresse à communiquer (100.x.y.z).

**Sur les autres laptops :** installer Tailscale, rejoindre le même réseau, renseigner `LOCAL_API_BASE=http://100.x.y.z:1234/v1`, puis :

```powershell
.\tools\aider\run-aider.ps1 -Backend local backend/main.py
```

## 2. Backend `kaggle` (secours)

1. Importer `tools/kaggle/serve_qwen.ipynb` sur https://www.kaggle.com/code (*File > Import Notebook*).
2. *Settings* : Accelerator **GPU T4 x2**, Internet **On** (compte vérifié par téléphone).
3. Renseigner `MODEL_GGUF` (même dépôt et quantification que LM Studio), puis *Run All*.
4. Copier la ligne `KAGGLE_API_BASE=...` affichée dans `tools/aider/.env`, puis :

```powershell
.\tools\aider\run-aider.ps1 -Backend kaggle backend/main.py
```

Limites : ~30 h GPU/semaine, 12 h par session, nouvelle URL à chaque session, notebook ouvert en permanence.
L'URL du tunnel est publique sans authentification : ne pas la diffuser, arrêter la session après usage.
Kaggle est prévu pour la data science, pas l'hébergement de serveurs : à garder en secours.

## 3. Backend `groq` (développement)

Clé gratuite sur https://console.groq.com/keys → `GROQ_API_KEY` dans `.env`, puis :

```powershell
.\tools\aider\run-aider.ps1 -Backend groq -Message "Ajoute la route GET /departments" backend/main.py
```

Le code envoyé part sur un service cloud : ne jamais y mettre de secrets.

## Fichiers

| Fichier | Rôle |
|---|---|
| `.aider.conf.yml` | Règles communes : pas de commit, pas de commande shell, format `whole`, pas de télémétrie |
| `.aider.model.settings.yml` | `reasoning_effort: none` (sinon Qwen épuise ses tokens sans écrire de code) |
| `run-aider.ps1` | Choix du backend, vérification du serveur, journaux par session dans `logs/aider/` |
| `.env.example` | Modèle du fichier `.env` (URL, clés) |
