# CHANGELOG — schéma de données et contrats d'API

Trace de l'harmonisation entre les groupes : **qui propose, qui valide, quand**.

## Référents du groupe 4 (agentique, projet A)

| Rôle | Nom |
|---|---|
| Référent data (DE) | Mhand |
| Référent API (DFS) | Touil |

## Statuts

- **PROPOSÉ** : envoyé aux autres groupes, en attente de retour
- **VALIDÉ** : accepté par les groupes concernés (préciser lesquels)
- **REJETÉ** : refusé (préciser pourquoi)

---

## Entrées

| ID | Date | Portée | Proposé par | Validé par | Statut | Description |
|---|---|---|---|---|---|---|
| H-001 | 2026-11-20 | Socle (4 groupes) | Groupe 4 (Mhand) | — | PROPOSÉ | Le socle commun ne garde que les tables partagées. Les tables d'emploi du temps (`rooms`, `equipments`, `room_equipments`, `room_unavailabilities`, `sessions`, `session_teachers`, `session_groups`, `user_unavailabilities`, `teacher_preferences`, `user_session_notes`, `calendar_syncs`, `notifications`) passent dans le projet B. |
| H-002 | 2026-11-20 | Socle (4 groupes) | Groupe 4 (Mhand) | — | PROPOSÉ | Ajout de `departments`, `programs.department_id`, `teacher_profiles` (statut, `reference_hours`, `max_extra_hours`) et `session_types.hetd_coefficient` (CM 1,5 ; TD 1 ; TP 1 ; EXAM 0). |
| H-003 | 2026-11-20 | Socle (4 groupes) | Groupe 4 (Touil) | — | PROPOSÉ | Contrat d'authentification OpenAPI : login, refresh, logout, `/users/me`, CRUD `/users`, `/users/{id}/roles`, `/roles`. JWT d'accès 15 min, refresh 7 jours révocable, rôles par route via `x-required-roles`. |
| H-004 | 2026-11-20 | Projet A (groupes 1 et 4) | Groupe 4 (Mhand) | — | PROPOSÉ | Tables du projet A : `teacher_wishes`, `service_assignments` (avec `group_id`, cycle DRAFT → VALIDATED, source MANUAL/ALGORITHM), `assignment_runs` ; vues `v_teacher_service` et `v_subject_coverage`. Fichier : `db/projet_a.sql`. |
| H-005 | 2026-11-20 | Projet A (groupes 1 et 4) | Groupe 4 (Touil) | — | PROPOSÉ | Contrat d'API du projet A : 17 chemins, 25 opérations (départements, enseignants, vœux, affectations, couverture, algorithme). Rôles par route (`x-required-roles`), codes d'erreur stables. `/services/generate` renommé en `/assignments/generate`. Fichier : `docs/openapi-projet-A.yaml`. |

---

## Questions ouvertes (à trancher avec le groupe 1)

- Peut-on valider une année s'il reste des heures non couvertes (409 ou simple avertissement) ?
- Les vœux portent-ils sur l'UE entière ou sur un volume (CM/TD/TP) ? Proposition : sur un volume.
- Faut-il une date limite de saisie des vœux (`academic_years.wish_deadline`) ?
- Couverture : un TD/TP se répète-t-il pour chaque groupe du même type ? (hypothèse de `v_subject_coverage`)
- Quelle route le projet B lit-il ? Proposition : `GET /assignments?status=VALIDATED`.
