# Relecture du ticket T-00 : base commune du projet A

- **Date :** 2026-12-28
- **Session :** `ceaa689d-c7e8-472c-92b9-8a4e73b81285`
- **Personne :** Mehdi
- **Modèles :** orchestrateur `claude-opus-5-5`, codeur `claude-sonnet-5-5`, relecteur `claude-opus-5-5`
- **Fichiers relus :** `backend/projet_a/` (8 nouveaux fichiers) et `backend/main.py` (+7 lignes : 1 import et 6 `include_router`)

## Résultat

- **Première relecture : BLOQUANT**, pour 1 défaut.
- **Après 1 boucle du codeur :** le défaut est corrigé. L'orchestrateur a vérifié la correction : le cas `Decimal` sort bien en 409, et les 60 tests donnent le même résultat qu'avant le ticket.
- **Tests :** T-00 n'a pas de tests à lui. Pour les 60 tests communs, on a 4 réussis et 56 échecs avant le ticket comme après, avec la même liste d'échecs. Les 56 échecs sont attendus, car aucune route du projet A n'existe encore.

## Rapport du relecteur (première relecture)

Verdict : BLOQUANT

### Défaut bloquant

- `backend/projet_a/errors.py:34-35` (appelé ligne 48) : `_response` transmet `details` tel quel à `JSONResponse`, qui le convertit en JSON avec un simple `json.dumps`. Or les colonnes d'heures sont en NUMERIC (`db/init.sql:91`, `db/projet_a.sql:40-41, 53, 93`), et psycopg les renvoie en `Decimal`. Les dates posent le même problème. `ApiError(409, "VOLUME_EXCEEDED", "...", {"remaining_hours": ...})` lève alors un `TypeError`, et le client reçoit un 500 au lieu du 409. → Passer `details` par `jsonable_encoder`.
  - **Corrigé** en 1 boucle : `"details": jsonable_encoder(details or {})`.

### Défauts non bloquants, et risques pour T-01 à T-06

- `errors.py:69-71` : `new_router` ne déclare ni modèle `Error` ni `responses` par défaut. Dès la première route qui a un paramètre, la documentation OpenAPI générée annoncera un 422 `HTTPValidationError` au format `{"detail": [...]}`, contraire au contrat. Les 401, 403, 404 et 409 n'y seront pas documentés.
- `errors.py:18` et `:50` : le code de repli `ERROR` n'est pas dans le contrat. Une `HTTPException(409)` sort donc avec le code `ERROR`. Consigne pour les tickets suivants : toute erreur métier passe par `ApiError`, jamais par `HTTPException`.
- `errors.py:51-53` : si le `detail` d'une `HTTPException` n'est pas un texte (un dict ou une liste), il est perdu sans avertissement.
- `errors.py:12-14` : les messages génériques des 401, 403 et 404 ne servent presque jamais. Starlette remplit toujours `detail`, en anglais par défaut : `raise HTTPException(404)` sort donc avec le message `"Not Found"`. Mieux vaut `ApiError(404, "NOT_FOUND", "...")` dans les routes.
- `errors.py:60` : la règle `"still referenced" in str(exc)` dépend de la langue des messages de PostgreSQL. Elle reprend aussi celle de `backend/main.py:45-46`, une duplication inévitable puisque `main.py` ne peut pas être modifié. `exc.diag` serait plus robuste.
- `errors.py:57-64` : seules 3 erreurs PostgreSQL sont converties. `NotNullViolation`, `StringDataRightTruncation` et `NumericValueOutOfRange` sortent en 500. Les tickets doivent donc borner leurs champs dans Pydantic (`max_length` du contrat, plafond sur les heures).
- `errors.py:62` : une clé étrangère inexistante donne 422, alors que `test_assignments.py:44` attend un 404 pour un volume inconnu. T-04 doit vérifier lui-même que le volume existe, et lever `ApiError(404, "NOT_FOUND", ...)`.
- `errors.py:41-66` : seules les erreurs levées dans une route sont converties. Un 405 (méthode absente), un 404 sur un chemin inconnu et une erreur imprévue (500) gardent le format par défaut.
- Pour tous les tickets : seules les routes déclarées sur le `router` créé par `new_router` sont converties. Un sous-routeur `APIRouter()` inclus dans ce `router` garde le format `{"detail"}`. Consigne : déclarer les routes uniquement avec `@router.<méthode>`.
- Hors du diff : les codes génériques (`UNAUTHORIZED`, `FORBIDDEN`, `NOT_FOUND`, `IN_USE`, `VALIDATION_ERROR`, et le repli `ERROR`) ne sont pas encore dans `docs/openapi-projet-A.yaml`. Il faut les y ajouter en passant par le CHANGELOG.

### Vérifié sans défaut

- Tous les imports de `errors.py` servent. Aucun nom ne masque une fonction Python, et il n'y a pas de code mort.
- L'ordre des `except` est correct, et la `HTTPException` de Starlette attrape aussi celle de FastAPI.
- `db.transaction()` annule la transaction avant que l'exception arrive à la route.
- Les 6 tags sont ceux du contrat.
- `main.py` ne contient que la ligne d'import et les 6 lignes `include_router`.
- Aucun appel à un LLM.

Hallucinations : aucune.
Fichiers hors périmètre : aucun.
