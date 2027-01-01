"""Compare le résultat des tests du projet A à la liste des échecs attendus (T-CI).

Usage : python3 .github/verifier-tests.py <sortie de pytest> .github/echecs-attendus.txt

Code de sortie 0 : seuls les tests attendus échouent.
Code de sortie 1 : un test échoue sans être attendu, ou un test attendu passe maintenant,
                   ou pytest ne s'est pas lancé. Le résumé est aussi écrit dans
                   $GITHUB_STEP_SUMMARY (page de la CI sur GitHub).
"""

import os
import re
import sys


def lire_attendus(chemin):
    attendus = set()
    with open(chemin, encoding="utf-8") as f:
        for ligne in f:
            ligne = ligne.split("#", 1)[0].strip()
            if ligne:
                attendus.add(ligne)
    return attendus


def lire_echecs(sortie):
    """Lignes « FAILED chemin::test - message » du résumé de pytest."""
    echecs = set()
    for ligne in sortie.splitlines():
        m = re.match(r"^(FAILED|ERROR) (\S+)", ligne)
        if m:
            echecs.add(m.group(2).split("tests/projet_a/", 1)[-1])
    return echecs


def main():
    sortie = open(sys.argv[1], encoding="utf-8", errors="replace").read()
    attendus = lire_attendus(sys.argv[2])

    # Dernière ligne de pytest, par exemple « 40 failed, 20 passed in 80.42s » (avec -q, sans « === »)
    bilan = re.search(r"^=*\s*(\d+ (?:passed|failed|errors?)\b.*?) in [\d.]+s", sortie, re.M)
    echecs = lire_echecs(sortie)
    nouveaux = sorted(echecs - attendus)
    repares = sorted(attendus - echecs)

    lignes = ["## Tests du projet A", ""]
    if not bilan:
        lignes.append("**pytest ne s'est pas lancé correctement** (API ou base injoignable ?). "
                      "Voir le journal de l'étape « Lancer les 60 tests ».")
    else:
        lignes.append(f"Résultat : `{bilan.group(1)}` ; échecs attendus : {len(attendus)}.")
        if nouveaux:
            lignes += ["", f"### ❌ {len(nouveaux)} échec(s) NON attendu(s) : régression ?", ""]
            lignes += [f"- `{t}`" for t in nouveaux]
        if repares:
            lignes += ["", f"### ❌ {len(repares)} test(s) attendus en échec qui passent maintenant",
                       "", "Bonne nouvelle : retirer ces lignes de `.github/echecs-attendus.txt`.", ""]
            lignes += [f"- `{t}`" for t in repares]
        if not nouveaux and not repares:
            lignes += ["", "✅ Aucun changement : seuls les tests attendus échouent."]

    texte = "\n".join(lignes)
    print(texte)
    resume = os.environ.get("GITHUB_STEP_SUMMARY")
    if resume:
        with open(resume, "a", encoding="utf-8") as f:
            f.write(texte + "\n")

    sys.exit(0 if bilan and not nouveaux and not repares else 1)


if __name__ == "__main__":
    main()
