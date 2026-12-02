# Tests d'acceptation — projet A

Tests en boîte noire du contrat [`docs/openapi-projet-A.yaml`](../../docs/openapi-projet-A.yaml) (H-005).
Écrits **avant** le code : ils sont communs aux groupes classique et agentique du projet A,
ce qui rend les métriques comparables (taux de passage au premier essai, taux final…).

## Lancer

```bash
docker compose down -v && docker compose up -d   # base recréée avec db/projet_a.sql
python -m pytest tests/projet_a -q
```

Variables : `API_URL` (défaut `http://localhost:8000`), `DATABASE_URL` (défaut `postgresql://sae:sae@localhost:5432/sae`).

Pour les métriques, produire un rapport JUnit : `python -m pytest tests/projet_a --junitxml=metrics/tests-projet-a.xml`

## Principe

- Chaque test crée son propre jeu de données en base (fixture `world`) puis le supprime :
  un département, une année, une UE avec **CM 20 h** et **TD 10 h**, **2 groupes de TD**, et les utilisateurs
  `admin`, `manager`, `teacher`, `teacher2`, `small` (quota de 10 HETD), `noprofile`, `student`.
- Les données sont insérées en SQL pour ne dépendre que des routes du projet A et du login.
- Le login suit l'hypothèse `POST /auth/login {email, password} -> {access_token}` (H-003).
  Si le contrat validé diffère, ne modifier que les constantes en tête de `conftest.py`.

## Couverture du contrat (60 tests)

| Fichier | Ce qui est vérifié |
|---|---|
| `test_access.py` | 401 sans jeton ou jeton invalide, 403 selon les rôles |
| `test_departments.py` | CRUD ADMIN, doublon 409, 404, 422 |
| `test_teachers.py` | Liste, profil upsert (201 puis 200), accès « soi », bilan HETD (20 h CM + 10 h TD = 40 HETD) |
| `test_wishes.py` | PENDING, doublon `ALREADY_EXISTS`, visibilité, verrouillage après acceptation |
| `test_assignments.py` | `VOLUME_EXCEEDED`, TD comptés par groupe, `TEACHER_OVER_SERVICE` non bloquant, `audit_logs`, `UNCOVERED_HOURS`, `NOT_DRAFT`, dévalidation |
| `test_coverage.py` | Heures à couvrir = prévues × groupes, `only_uncovered` |
| `test_generate.py` | `dry_run` n'écrit rien, volumes respectés, MANUAL conservées, historique des runs |

Les tests de `generate` vérifient le **contrat** et les invariants, pas la qualité de l'algorithme
(qui sera évaluée à part : score, temps, heures non couvertes).
