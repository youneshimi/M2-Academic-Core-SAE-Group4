"""Mesure d'un run Claude Code (tâche T-MESURE).

Lit le transcript d'une session (et ceux de ses sous-agents), puis calcule :
tokens_entree, tokens_cache, tokens_sortie, cout_equiv_usd et duree_agent_s.
Ne lit ni n'affiche le texte des échanges : seulement les compteurs et les heures.

Usage (depuis la racine du dépôt) :
    python journal/mesure.py <session>            # affiche la mesure
    python journal/mesure.py <session> --ecrire   # remplit la ligne de journal/taches.csv
    python journal/mesure.py --tout --ecrire      # toutes les lignes dont les colonnes sont vides

Les règles de lecture sont celles de docs/metriques-groupe4.md :
- une réponse est écrite sur plusieurs lignes : on la compte une fois (message.id) ;
- seuls les messages avec origin.kind = "human" sont des prompts ;
- les sous-agents sont dans <session>/subagents/agent-<id>.jsonl et s'ajoutent à la session.
"""

import argparse
import csv
import json
import re
import sys
from datetime import datetime
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
JOURNAL = RACINE / "journal" / "taches.csv"

# Prix en dollars par million de tokens (tarif API Anthropic, relevé le 2027-01-02).
# Écriture en cache : 1,25 x l'entrée pour 5 min, 2 x l'entrée pour 1 h.
# Vérifié sur une session dont Claude Code donne lui-même le coût (cost-state) :
# même résultat au centième de centime.
PRIX = {
    "claude-opus-5-5": {"entree": 4.00, "sortie": 20.00, "lecture_cache": 0.20},
    "claude-opus-5-6": {"entree": 4.00, "sortie": 20.00, "lecture_cache": 0.20},
    "claude-sonnet-5-5": {"entree": 2.00, "sortie": 10.00, "lecture_cache": 0.10},
    "claude-sonnet-5-6": {"entree": 2.00, "sortie": 10.00, "lecture_cache": 0.10},
    # Haiku : lecture du cache supposée à 10 % de l'entrée, comme les autres modèles (non vérifié).
    "claude-haiku-5-5": {"entree": 0.10, "sortie": 0.50, "lecture_cache": 0.01},
}

COLONNES = ["tokens_entree", "tokens_cache", "tokens_sortie", "cout_equiv_usd", "duree_agent_s"]


def dossier_projet():
    """~/.claude/projects/<chemin du dépôt, où chaque caractère spécial devient '-'>."""
    nom = re.sub(r"[^A-Za-z0-9]", "-", str(RACINE))
    return Path.home() / ".claude" / "projects" / nom


def heure(texte):
    return datetime.fromisoformat(texte.replace("Z", "+00:00"))


def lire(fichier):
    with open(fichier, encoding="utf-8") as f:
        for ligne in f:
            ligne = ligne.strip()
            if ligne:
                yield json.loads(ligne)


def est_prompt_humain(d):
    if d.get("type") != "user" or d.get("isSidechain"):
        return False
    origine = d.get("origin")
    return isinstance(origine, dict) and origine.get("kind") == "human"


def mesurer(session, projet):
    principal = projet / f"{session}.jsonl"
    if not principal.exists():
        raise SystemExit(f"Transcript introuvable : {principal}")
    fichiers = [principal] + sorted((projet / session / "subagents").glob("agent-*.jsonl"))

    reponses = {}      # message.id -> (modèle, usage) : la dernière ligne gagne
    prompts = []       # heures des messages humains (session principale)
    activite = []      # heures où l'agent travaille (toutes les sessions)

    for fichier in fichiers:
        for d in lire(fichier):
            t = d.get("timestamp")
            if fichier == principal and est_prompt_humain(d):
                prompts.append(heure(t))
                continue
            if d.get("type") == "assistant":
                msg = d.get("message", {})
                if msg.get("model") == "<synthetic>":
                    continue
                reponses[msg.get("id") or d.get("uuid")] = (msg.get("model"), msg.get("usage") or {})
                activite.append(heure(t))
            elif d.get("type") == "user" and t:
                activite.append(heure(t))  # résultats d'outils, retours des sous-agents

    entree = cache = sortie = 0
    cout = 0.0
    inconnus = set()
    par_modele = {}
    for modele, u in reponses.values():
        e = u.get("input_tokens", 0)
        lc = u.get("cache_read_input_tokens", 0)
        ec = u.get("cache_creation_input_tokens", 0)
        s = u.get("output_tokens", 0)
        detail = u.get("cache_creation") or {}
        ec_1h = detail.get("ephemeral_1h_input_tokens", 0)
        ec_5m = ec - ec_1h
        entree += e + ec
        cache += lc
        sortie += s
        par_modele[modele] = par_modele.get(modele, 0) + 1
        p = PRIX.get(modele)
        if p is None:
            inconnus.add(modele)
            continue
        cout += (e * p["entree"] + s * p["sortie"] + lc * p["lecture_cache"]
                 + ec_5m * p["entree"] * 1.25 + ec_1h * p["entree"] * 2) / 1e6

    # Durée : pour chaque prompt humain, de son heure à la dernière activité
    # de l'agent avant le prompt suivant. Le temps où l'humain lit ou répond ne compte pas.
    prompts.sort()
    activite.sort()
    duree = 0.0
    for i, debut in enumerate(prompts):
        fin = prompts[i + 1] if i + 1 < len(prompts) else None
        dans = [a for a in activite if a >= debut and (fin is None or a < fin)]
        if dans:
            duree += (dans[-1] - debut).total_seconds()

    return {
        "tokens_entree": entree,
        "tokens_cache": cache,
        "tokens_sortie": sortie,
        "cout_equiv_usd": "" if inconnus else f"{cout:.2f}",
        "duree_agent_s": round(duree),
        "_prompts": len(prompts),
        "_reponses": par_modele,
        "_sous_agents": len(fichiers) - 1,
        "_inconnus": inconnus,
    }


def afficher(session, m):
    print(f"Session {session}")
    print(f"  sous-agents : {m['_sous_agents']}, prompts humains : {m['_prompts']}")
    print(f"  réponses par modèle : {m['_reponses']}")
    for c in COLONNES:
        print(f"  {c} = {m[c]}")
    if m["_inconnus"]:
        print(f"  ATTENTION : modèle sans prix {sorted(m['_inconnus'])}, coût laissé vide")


def ecrire(mesures, forcer):
    with open(JOURNAL, encoding="utf-8", newline="") as f:
        lignes = list(csv.reader(f))
    entete = lignes[0]
    i_session = entete.index("session")
    modifiees = 0
    for ligne in lignes[1:]:
        m = mesures.get(ligne[i_session]) if len(ligne) > i_session else None
        if not m:
            continue
        for c in COLONNES:
            i = entete.index(c)
            if forcer or not ligne[i]:
                ligne[i] = str(m[c])
        modifiees += 1
    with open(JOURNAL, "w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(lignes)
    print(f"{modifiees} ligne(s) mise(s) à jour dans {JOURNAL.relative_to(RACINE)}")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("session", nargs="?", help="identifiant de la session (colonne session)")
    ap.add_argument("--tout", action="store_true", help="toutes les sessions du journal")
    ap.add_argument("--ecrire", action="store_true", help="remplir journal/taches.csv")
    ap.add_argument("--forcer", action="store_true", help="écraser les valeurs déjà remplies")
    ap.add_argument("--projet", type=Path, help="dossier des transcripts (par défaut : calculé)")
    args = ap.parse_args()

    projet = args.projet or dossier_projet()
    if args.tout:
        with open(JOURNAL, encoding="utf-8", newline="") as f:
            sessions = [r["session"] for r in csv.DictReader(f) if r.get("session")]
    elif args.session:
        sessions = [args.session]
    else:
        ap.error("donner une session ou --tout")

    mesures = {}
    for s in sessions:
        if not (projet / f"{s}.jsonl").exists():
            print(f"Session {s} : transcript absent de ce poste, ignorée")
            continue
        mesures[s] = mesurer(s, projet)
        afficher(s, mesures[s])
    if args.ecrire and mesures:
        ecrire(mesures, args.forcer)


if __name__ == "__main__":
    main()
