# Relecture du ticket T-04 : affectations

- **Date :** 2026-12-28
- **Session :** `325b33d9-d467-4a96-805a-59b45babe70b`
- **Personne :** Yousra
- **Modèles :** orchestrateur `claude-opus-5-5`, codeur `claude-sonnet-5-5`, relecteur `claude-opus-5-5`
- **Fichier relu :** `backend/projet_a/assignments.py` (+258 lignes ; avant le ticket, il ne contenait que le `router`)
- **Routes :** `GET` `POST` `/assignments`, `PUT` `DELETE` `/assignments/{id}`, `POST /assignments/validate`. `POST /assignments/unvalidate` (T-04b) n'est pas codée : elle attend l'accord du groupe 1.

## Résultat

- **Tests avant le ticket :** 1 réussi sur 14. `test_volume_inconnu_404` passait seulement parce que la route n'existait pas.
- **Premier run du codeur :** 13 réussis sur 14.
- **Première relecture : BLOQUANT**, pour 3 défauts.
- **Après 1 boucle du codeur :** les 3 défauts sont corrigés. L'orchestrateur a relancé les tests et vérifié les corrections dans le code : on a toujours 13 réussis sur 14.
- **Échec attendu :** `test_devalidation_par_admin`, car il appelle `POST /assignments/unvalidate` (T-04b, en attente du groupe 1).

## Rapport du relecteur (première relecture)

Verdict : BLOQUANT

### Défauts bloquants

- `assignments.py:102` (avec 110-117) : le code vérifie que le groupe existe, mais pas qu'il correspond au volume (même filière, même année, même type). Chaque groupe hors sujet ouvrait donc `planned_hours` de plus, et `VOLUME_EXCEEDED` se contournait. Ces heures faussaient aussi `v_subject_coverage`, si bien que `/validate` pouvait passer à tort.
  - **Corrigé :** on exige `program_id`, `academic_year_id` et `group_type = code du type de séance`. Sinon : 422 `VALIDATION_ERROR`.
- `assignments.py:106` : `YEAR_VALIDATED` bloquait toute l'année, alors que `/validate` valide par département. Une fois un département validé, les autres ne pouvaient plus être complétés.
  - **Corrigé :** le contrôle ne porte plus que sur l'année et le département du volume. Un commentaire dit que ce choix reste à valider avec le groupe 1.
- `assignments.py:224` : `POST /assignments/validate` n'avait pas de `response_model`.
  - **Corrigé :** `response_model=ValidateResult` (`validated_count: int`).

### Défauts non bloquants (restent à traiter)

- ~~Import inutilisé de `get_current_user`~~ : retiré pendant la boucle.
- Aucun verrou dans `/validate` : un `PUT`, un `DELETE` ou un `POST` lancé en même temps peut passer entre le calcul de `UNCOVERED_HOURS` et l'`UPDATE`.
- Le sur-service se déclenche dès qu'on dépasse `reference_hours`. Or `v_teacher_service` ne classe OVER qu'au-delà de `reference_hours + max_extra_hours`.
- Un enseignant sans `teacher_profiles` ne reçoit jamais l'alerte de sur-service. N'importe quel utilisateur peut être affecté : le rôle TEACHER n'est pas vérifié.
- Le payload d'audit n'a pas le même format partout : le `Decimal` sort en chaîne dans `POST` et `PUT`, en float dans `DELETE`. L'audit d'un `UPDATE` ne garde pas les anciennes valeurs.
- Le `DELETE` ne contrôle pas `YEAR_VALIDATED`, contrairement au `POST` et au `PUT`.
- `status`, `source` et le filtre `status` sont des `str` : la doc OpenAPI ne montre pas les enums du contrat. Un `Literal` suffirait. Le `Decimal` d'entrée apparaît comme `number | string`.
- Le contrôle d'existence utilise `_SELECT` (5 jointures) là où un `SELECT 1` suffit.
- Les HETD du message de sur-service s'affichent avec 4 décimales (« 30.0000 »).

### Vérifié, aucun défaut

Réutilisation de `query`, `query_one` et `transaction`, doublon traité par la contrainte UNIQUE (`ALREADY_EXISTS`), erreurs levées par `ApiError`, « TEACHER (soi) » respecté, audit avec le bon `actor_user_id` et le bon `entity_id`. Aucune hallucination de table ou de colonne. Aucun fichier hors périmètre.

## Points à faire valider par le groupe 1

1. La portée de `YEAR_VALIDATED` : toute l'année, ou année et département (le choix actuel).
2. La correspondance entre le groupe et le volume : `group_type` = code du type de séance (hypothèse de `v_subject_coverage`). Conséquence : un CM ne peut avoir qu'un groupe de type `CM` ; un groupe `PROMO` est refusé.
3. Un volume EXAM exige-t-il un groupe ?
4. Le seuil du sur-service : `reference_hours`, ou `reference_hours + max_extra_hours`.
5. Un enseignant ou un groupe inconnu donne 404 (choix actuel), alors que la clé étrangère seule donnerait 422.
6. L'audit de `VALIDATE` : une seule ligne avec `entity_id` NULL (choix actuel), ou une ligne par affectation.
7. `UNCOVERED_HOURS` doit-il bloquer ou seulement avertir ? Question ouverte dans le contrat.
8. Faut-il interdire d'affecter un utilisateur qui n'est pas TEACHER, ou qui n'a pas de profil ?
9. Le `PUT` d'une affectation de source ALGORITHM garde `source` et `run_id` : faut-il la repasser en MANUAL ?
10. Les codes génériques (`NOT_FOUND`, `VALIDATION_ERROR`), déjà prévus dans la tâche T-GROUPE1.
