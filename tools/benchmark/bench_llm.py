"""Benchmark de modèles servis par LM Studio (ou toute API compatible OpenAI).

Pour chaque combinaison (modèle, mode, tâche, essai), le script mesure :
- la durée, les tokens (prompt, générés, raisonnement) et la vitesse ;
- la réussite : est-ce que le code généré passe des tests cachés, écrits à l'avance ?

Le taux de réussite au premier essai suit la méthode pass@1 de HumanEval
(Chen et al., 2021, « Evaluating Large Language Models Trained on Code »).

Exemples :
    python tools/benchmark/bench_llm.py --models qwen/qwen3.5-9b
    python tools/benchmark/bench_llm.py --models qwen/qwen3.5-9b --modes no_think default --runs 3

Modes :
    no_think : envoie reasoning_effort="none", ce qui désactive le raisonnement (modèles Qwen3.5)
    default  : réglage par défaut du modèle (raisonnement activé s'il en a un)

Seule la bibliothèque standard est utilisée : rien à installer.
Le code généré par le modèle est exécuté dans un dossier temporaire, avec un délai maximal.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

SYSTEM_PROMPT = (
    "Tu es un développeur Python. Réponds uniquement avec un seul bloc de code ```python``` "
    "contenant la fonction demandée et ses imports (bibliothèque standard uniquement). "
    "Pas de tests, pas d'exemple d'utilisation, pas d'explication."
)

# Chaque tâche contient une consigne envoyée au modèle et des tests cachés,
# exécutés après le code généré.
TASKS = {
    "palindrome": {
        "func": "is_palindrome",
        "prompt": (
            "Écris une fonction `is_palindrome(text: str) -> bool` qui renvoie True si le texte est un "
            "palindrome, en ignorant la casse, les espaces, la ponctuation et les accents. "
            "Une chaîne vide ou sans lettres est un palindrome."
        ),
        "tests": """
assert is_palindrome("kayak") is True
assert is_palindrome("Kayak") is True
assert is_palindrome("Engage le jeu que je le gagne") is True
assert is_palindrome("Ésope reste ici et se repose") is True
assert is_palindrome("bonjour") is False
assert is_palindrome("") is True
""",
    },
    "hetd": {
        "func": "to_hetd",
        "prompt": (
            "Écris une fonction `to_hetd(hours: float, session_type: str) -> float` qui convertit des heures "
            "d'enseignement en heures équivalent TD. Coefficients : CM = 1.5, TD = 1, TP = 1. "
            "Le type est insensible à la casse ('cm' est valide). Lève ValueError si le type est inconnu "
            "ou si les heures sont négatives. Arrondis le résultat à 2 décimales."
        ),
        "tests": """
assert to_hetd(10, "CM") == 15.0
assert to_hetd(10, "cm") == 15.0
assert to_hetd(12, "TD") == 12.0
assert to_hetd(7.5, "TP") == 7.5
assert to_hetd(1.5, "CM") == 2.25
assert to_hetd(0, "CM") == 0.0
for bad in [(5, "EXAM"), (5, "XX"), (-1, "TD")]:
    try:
        to_hetd(*bad)
    except ValueError:
        pass
    else:
        raise AssertionError(f"ValueError attendue pour {bad}")
""",
    },
    "service_balance": {
        "func": "service_balance",
        "prompt": (
            "Écris une fonction `service_balance(reference_hours: float, assignments: list[tuple[str, float]]) -> dict`. "
            "`assignments` est une liste de couples (type_de_seance, heures). Les types CM, TD, TP sont insensibles "
            "à la casse, avec les coefficients équivalent TD suivants : CM = 1.5, TD = 1, TP = 1. "
            "La fonction renvoie un dict avec exactement les clés : "
            "'done' = total des heures en équivalent TD (arrondi à 2 décimales), "
            "'balance' = done - reference_hours (arrondi à 2 décimales), "
            "'status' = 'SOUS_SERVICE' si balance < 0, 'SUR_SERVICE' si balance > 0, 'EQUILIBRE' sinon. "
            "Lève ValueError si un type de séance est inconnu."
        ),
        "tests": """
r = service_balance(192, [("CM", 40), ("TD", 100), ("TP", 30)])
assert r == {"done": 190.0, "balance": -2.0, "status": "SOUS_SERVICE"}, r
r = service_balance(192, [("CM", 48), ("TD", 120)])
assert r == {"done": 192.0, "balance": 0.0, "status": "EQUILIBRE"}, r
r = service_balance(192, [("cm", 60), ("TD", 150)])
assert r == {"done": 240.0, "balance": 48.0, "status": "SUR_SERVICE"}, r
r = service_balance(384, [])
assert r == {"done": 0.0, "balance": -384.0, "status": "SOUS_SERVICE"}, r
try:
    service_balance(192, [("EXAM", 3)])
except ValueError:
    pass
else:
    raise AssertionError("ValueError attendue pour EXAM")
""",
    },
}

DEFAULT_MAX_TOKENS = {"no_think": 1024, "default": 4096}
CODE_BLOCK = re.compile(r"```(?:python|py)?[ \t]*\n(.*?)```", re.DOTALL)
THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL)

CSV_FIELDS = [
    "timestamp", "gpu", "model", "mode", "task", "run", "duration_s", "prompt_tokens",
    "completion_tokens", "reasoning_tokens", "tokens_per_s", "finish_reason", "success", "error",
]


def gpu_info() -> str:
    """Nom du GPU et VRAM utilisée au démarrage (renvoie « inconnu » si nvidia-smi est absent)."""
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.used,memory.total", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=10,
        )
        return out.stdout.strip().splitlines()[0] if out.returncode == 0 else "inconnu"
    except (OSError, subprocess.SubprocessError, IndexError):
        return "inconnu"


def call_model(base_url: str, model: str, mode: str, prompt: str, max_tokens: int, temperature: float) -> dict:
    body = {
        "model": model,
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if mode == "no_think":
        body["reasoning_effort"] = "none"
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=900) as resp:
        return json.load(resp)


def extract_code(text: str, func: str) -> str | None:
    text = THINK_BLOCK.sub("", text or "")
    for block in CODE_BLOCK.findall(text):
        if f"def {func}" in block:
            return block
    return text if f"def {func}" in text else None


def run_hidden_tests(code: str, tests: str) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "solution.py"
        path.write_text(code + "\n\n" + tests, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(path)], cwd=tmp, capture_output=True, text=True, timeout=20,
            )
        except subprocess.TimeoutExpired:
            return False, "timeout (20 s)"
    if proc.returncode == 0:
        return True, ""
    lines = (proc.stderr or proc.stdout).strip().splitlines()
    return False, lines[-1][:200] if lines else f"code retour {proc.returncode}"


def bench_one(args, gpu: str, model: str, mode: str, task_name: str, run: int) -> dict:
    task = TASKS[task_name]
    max_tokens = args.max_tokens or DEFAULT_MAX_TOKENS[mode]
    row = {"timestamp": datetime.now().isoformat(timespec="seconds"), "gpu": gpu, "model": model,
           "mode": mode, "task": task_name, "run": run}
    t0 = time.perf_counter()
    try:
        resp = call_model(args.base_url, model, mode, task["prompt"], max_tokens, args.temperature)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        detail = exc.read().decode("utf-8", "replace")[:200] if isinstance(exc, urllib.error.HTTPError) else str(exc)
        return {**row, "duration_s": round(time.perf_counter() - t0, 2), "success": False, "error": f"API: {detail}"}
    duration = time.perf_counter() - t0

    usage = resp.get("usage") or {}
    completion = usage.get("completion_tokens") or 0
    choice = resp["choices"][0]
    code = extract_code(choice["message"].get("content") or "", task["func"])
    if code is None:
        success, error = False, "pas de code exploitable dans la réponse"
    else:
        success, error = run_hidden_tests(code, task["tests"])
    return {
        **row,
        "duration_s": round(duration, 2),
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": completion,
        "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0),
        "tokens_per_s": round(completion / duration, 1) if duration > 0 else None,
        "finish_reason": choice.get("finish_reason"),
        "success": success,
        "error": error,
    }


def print_summary(rows: list[dict]) -> None:
    print("\n=== Résumé par modèle et par mode ===")
    print(f"{'modèle':<34} {'mode':<9} {'réussite':>9} {'durée moy.':>11} {'tok/s moy.':>11} {'raisonnement moy.':>18}")
    groups: dict[tuple[str, str], list[dict]] = {}
    for r in rows:
        groups.setdefault((r["model"], r["mode"]), []).append(r)
    for (model, mode), rs in groups.items():
        ok = sum(1 for r in rs if r["success"])
        speeds = [r["tokens_per_s"] for r in rs if r.get("tokens_per_s")]
        reasoning = [r.get("reasoning_tokens") or 0 for r in rs]
        print(f"{model:<34} {mode:<9} {ok:>3}/{len(rs):<3} "
              f"{statistics.mean(r['duration_s'] for r in rs):>9.1f} s "
              f"{(statistics.mean(speeds) if speeds else 0):>11.1f} "
              f"{statistics.mean(reasoning):>18.0f}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", default="http://localhost:1234/v1")
    parser.add_argument("--models", nargs="+", required=True, help="identifiants donnés par GET /v1/models")
    parser.add_argument("--modes", nargs="+", default=["no_think"], choices=sorted(DEFAULT_MAX_TOKENS))
    parser.add_argument("--tasks", nargs="+", default=list(TASKS), choices=list(TASKS))
    parser.add_argument("--runs", type=int, default=3, help="nombre d'essais par tâche")
    parser.add_argument("--max-tokens", type=int, default=None, help="sinon 1024 (no_think) ou 4096 (default)")
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).parent / "results")
    args = parser.parse_args()

    gpu = gpu_info()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = args.out_dir / f"bench_{datetime.now():%Y%m%d_%H%M%S}.csv"
    print(f"GPU : {gpu}\nRésultats : {out}\n")

    rows = []
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for model in args.models:
            for mode in args.modes:
                for task_name in args.tasks:
                    for run in range(1, args.runs + 1):
                        row = bench_one(args, gpu, model, mode, task_name, run)
                        writer.writerow(row)
                        f.flush()
                        rows.append(row)
                        status = "OK " if row["success"] else "ÉCHEC"
                        print(f"[{status}] {model} | {mode} | {task_name} #{run} | {row['duration_s']} s | "
                              f"{row.get('tokens_per_s')} tok/s | {row.get('error') or ''}")
    print_summary(rows)


if __name__ == "__main__":
    main()
