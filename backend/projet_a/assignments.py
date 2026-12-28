"""Affectations : quotas par volume, sur-service, validation d'une année."""
from datetime import datetime
from decimal import Decimal

from fastapi import Depends, Query, Response
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from db import query, query_one, transaction
from projet_a.errors import ApiError, new_router
from security import require_roles

router = new_router(tags=["Affectations"])

MAX_HOURS = Decimal("9999.99")  # colonne NUMERIC(6,2)


class AssignmentInput(BaseModel):
    teacher_id: int
    subject_volume_id: int
    group_id: int | None = None
    assigned_hours: Decimal = Field(gt=0, le=MAX_HOURS, decimal_places=2)


class Assignment(BaseModel):
    id: int
    teacher_id: int
    subject_volume_id: int
    group_id: int | None
    assigned_hours: float
    status: str
    source: str
    run_id: int | None
    hetd_hours: float
    created_by: int | None
    created_at: datetime
    validated_by: int | None
    validated_at: datetime | None


class AssignmentWarning(BaseModel):
    code: str
    message: str


class AssignmentWithWarnings(Assignment):
    warnings: list[AssignmentWarning]


class Scope(BaseModel):
    academic_year_id: int
    department_id: int | None = None


class ValidateResult(BaseModel):
    validated_count: int


_FROM = """
    FROM service_assignments sa
    JOIN subject_volumes sv ON sv.id = sa.subject_volume_id
    JOIN session_types st   ON st.id = sv.session_type_id
    JOIN subjects s         ON s.id = sv.subject_id
    JOIN semesters sem      ON sem.id = s.semester_id
    JOIN programs p         ON p.id = s.program_id
"""
_SELECT = "SELECT sa.*, sa.assigned_hours * st.hetd_coefficient AS hetd_hours" + _FROM


def _audit(conn, user: dict, action: str, entity_id: int | None, payload: dict) -> None:
    query(
        "INSERT INTO audit_logs (actor_user_id, action, entity, entity_id, payload) "
        "VALUES (%s, %s, 'service_assignments', %s, %s)",
        (user["id"], action, entity_id, Jsonb(payload)),
        conn,
    )


def _get_assignment(assignment_id: int, conn=None) -> dict | None:
    return query_one(_SELECT + " WHERE sa.id = %s", (assignment_id,), conn)


def _save(conn, user: dict, body: AssignmentInput, assignment_id: int | None) -> dict:
    """Contrôle les règles métier puis insère (assignment_id None) ou met à jour l'affectation."""
    # Le verrou sur le volume sérialise les affectations concurrentes du même volume
    volume = query_one(
        """
        SELECT sv.planned_hours, st.code AS session_type, st.hetd_coefficient, sem.academic_year_id,
               s.program_id, p.department_id
        FROM subject_volumes sv
        JOIN session_types st ON st.id = sv.session_type_id
        JOIN subjects s       ON s.id = sv.subject_id
        JOIN semesters sem    ON sem.id = s.semester_id
        JOIN programs p       ON p.id = s.program_id
        WHERE sv.id = %s
        FOR UPDATE OF sv
        """,
        (body.subject_volume_id,),
        conn,
    )
    if not volume:
        raise ApiError(404, "NOT_FOUND", "Volume introuvable", {"subject_volume_id": body.subject_volume_id})
    if not query_one("SELECT 1 FROM users WHERE id = %s", (body.teacher_id,), conn):
        raise ApiError(404, "NOT_FOUND", "Enseignant introuvable", {"teacher_id": body.teacher_id})
    is_cm = volume["session_type"] == "CM"
    if body.group_id is None and not is_cm:
        raise ApiError(422, "VALIDATION_ERROR", "group_id est requis pour un TD ou un TP")
    if body.group_id is not None:
        group = query_one("SELECT program_id, academic_year_id, group_type FROM groups WHERE id = %s",
                          (body.group_id,), conn)
        if not group:
            raise ApiError(404, "NOT_FOUND", "Groupe introuvable", {"group_id": body.group_id})
        # Même hypothèse que la vue v_subject_coverage : filière, année et type du groupe = ceux du volume
        if (group["program_id"], group["academic_year_id"], group["group_type"]) != (
                volume["program_id"], volume["academic_year_id"], volume["session_type"]):
            raise ApiError(422, "VALIDATION_ERROR", "Le groupe ne correspond pas au volume (filière, année ou type)",
                           {"group_id": body.group_id})

    # À valider avec le groupe 1 : le verrou porte sur le département du volume (comme /validate),
    # pas sur toute l'année.
    year_id = volume["academic_year_id"]
    if query_one(
        _SELECT + " WHERE sem.academic_year_id = %s AND p.department_id IS NOT DISTINCT FROM %s "
                  "AND sa.status = 'VALIDATED' LIMIT 1",
        (year_id, volume["department_id"]),
        conn,
    ):
        raise ApiError(409, "YEAR_VALIDATED", "L'année est déjà validée pour ce département",
                       {"academic_year_id": year_id, "department_id": volume["department_id"]})

    # Un CM se compte pour la promo entière, un TD/TP par groupe
    already = query_one(
        """
        SELECT COALESCE(SUM(assigned_hours), 0) AS hours FROM service_assignments
        WHERE subject_volume_id = %s AND id IS DISTINCT FROM %s AND (%s OR group_id = %s)
        """,
        (body.subject_volume_id, assignment_id, is_cm, body.group_id),
        conn,
    )["hours"]
    if already + body.assigned_hours > volume["planned_hours"]:
        raise ApiError(409, "VOLUME_EXCEEDED", "Les heures à couvrir du volume seraient dépassées", {
            "planned_hours": volume["planned_hours"],
            "already_assigned_hours": already,
            "requested_hours": body.assigned_hours,
        })

    # HETD de l'enseignant sur l'année, hors cette affectation
    other_hetd = query_one(
        "SELECT COALESCE(SUM(sa.assigned_hours * st.hetd_coefficient), 0) AS hetd" + _FROM
        + " WHERE sa.teacher_id = %s AND sem.academic_year_id = %s AND sa.id IS DISTINCT FROM %s",
        (body.teacher_id, year_id, assignment_id),
        conn,
    )["hetd"]
    profile = query_one("SELECT reference_hours FROM teacher_profiles WHERE user_id = %s", (body.teacher_id,), conn)
    total_hetd = other_hetd + body.assigned_hours * volume["hetd_coefficient"]
    warnings = []
    if profile and total_hetd > profile["reference_hours"]:
        warnings.append({
            "code": "TEACHER_OVER_SERVICE",
            "message": f"Sur-service : {total_hetd} HETD pour {profile['reference_hours']} HETD de référence",
        })

    values = (body.teacher_id, body.subject_volume_id, body.group_id, body.assigned_hours)
    if assignment_id is None:
        saved_id = query_one(
            "INSERT INTO service_assignments (teacher_id, subject_volume_id, group_id, assigned_hours, created_by) "
            "VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (*values, user["id"]),
            conn,
        )["id"]
    else:
        saved_id = query_one(
            "UPDATE service_assignments SET teacher_id = %s, subject_volume_id = %s, group_id = %s, "
            "assigned_hours = %s WHERE id = %s RETURNING id",
            (*values, assignment_id),
            conn,
        )["id"]
    _audit(conn, user, "CREATE" if assignment_id is None else "UPDATE", saved_id, body.model_dump(mode="json"))
    return {**_get_assignment(saved_id, conn), "warnings": warnings}


def _draft_or_error(conn, assignment_id: int) -> dict:
    """Affectation verrouillée, 404 si inconnue, 409 NOT_DRAFT si déjà validée."""
    row = query_one("SELECT status FROM service_assignments WHERE id = %s FOR UPDATE", (assignment_id,), conn)
    if not row:
        raise ApiError(404, "NOT_FOUND", "Affectation introuvable", {"id": assignment_id})
    if row["status"] != "DRAFT":
        raise ApiError(409, "NOT_DRAFT", "Seule une affectation au statut DRAFT peut être modifiée",
                       {"id": assignment_id, "status": row["status"]})
    return row


@router.get("/assignments", response_model=list[Assignment])
def list_assignments(
    academic_year_id: int | None = None,
    department_id: int | None = None,
    teacher_id: int | None = None,
    subject_id: int | None = None,
    group_id: int | None = None,
    status: str | None = Query(None, pattern="^(DRAFT|VALIDATED)$"),
    user: dict = Depends(require_roles("ADMIN", "MANAGER", "TEACHER")),
):
    if not {"ADMIN", "MANAGER"} & set(user["roles"]):
        teacher_id = user["id"]  # un enseignant ne voit que ses affectations
    filters = {
        "sem.academic_year_id": academic_year_id,
        "p.department_id": department_id,
        "sa.teacher_id": teacher_id,
        "sv.subject_id": subject_id,
        "sa.group_id": group_id,
        "sa.status": status,
    }
    active = {col: val for col, val in filters.items() if val is not None}
    where = " AND ".join(f"{col} = %s" for col in active) or "TRUE"
    return query(_SELECT + f" WHERE {where} ORDER BY sa.id", tuple(active.values()))


@router.post("/assignments", status_code=201, response_model=AssignmentWithWarnings)
def create_assignment(body: AssignmentInput, user: dict = Depends(require_roles("MANAGER"))):
    with transaction() as conn:
        return _save(conn, user, body, None)


@router.put("/assignments/{assignment_id}", response_model=AssignmentWithWarnings)
def update_assignment(assignment_id: int, body: AssignmentInput, user: dict = Depends(require_roles("MANAGER"))):
    with transaction() as conn:
        _draft_or_error(conn, assignment_id)
        return _save(conn, user, body, assignment_id)


@router.delete("/assignments/{assignment_id}", status_code=204)
def delete_assignment(assignment_id: int, user: dict = Depends(require_roles("MANAGER"))):
    with transaction() as conn:
        _draft_or_error(conn, assignment_id)
        deleted = _get_assignment(assignment_id, conn)
        query("DELETE FROM service_assignments WHERE id = %s", (assignment_id,), conn)
        _audit(conn, user, "DELETE", assignment_id, {
            "teacher_id": deleted["teacher_id"],
            "subject_volume_id": deleted["subject_volume_id"],
            "group_id": deleted["group_id"],
            "assigned_hours": float(deleted["assigned_hours"]),
        })
    return Response(status_code=204)


@router.post("/assignments/validate", response_model=ValidateResult)
def validate_assignments(scope: Scope, user: dict = Depends(require_roles("MANAGER"))):
    in_scope = "sem.academic_year_id = %s AND (%s::int IS NULL OR p.department_id = %s)"
    scope_params = (scope.academic_year_id, scope.department_id, scope.department_id)
    with transaction() as conn:
        uncovered = query_one(
            """
            SELECT COALESCE(SUM(vc.required_hours - vc.assigned_hours), 0) AS hours
            FROM v_subject_coverage vc
            JOIN subjects s    ON s.id = vc.subject_id
            JOIN semesters sem ON sem.id = s.semester_id
            JOIN programs p    ON p.id = s.program_id
            WHERE vc.required_hours > vc.assigned_hours AND """ + in_scope,
            scope_params,
            conn,
        )["hours"]
        if uncovered > 0:
            raise ApiError(409, "UNCOVERED_HOURS", "Il reste des heures non couvertes",
                           {"uncovered_hours": uncovered})
        validated = query(
            """
            UPDATE service_assignments SET status = 'VALIDATED', validated_by = %s, validated_at = now()
            WHERE status = 'DRAFT' AND id IN (
                SELECT sa.id FROM service_assignments sa
                JOIN subject_volumes sv ON sv.id = sa.subject_volume_id
                JOIN subjects s         ON s.id = sv.subject_id
                JOIN semesters sem      ON sem.id = s.semester_id
                JOIN programs p         ON p.id = s.program_id
                WHERE """ + in_scope + """
            )
            RETURNING id
            """,
            (user["id"], *scope_params),
            conn,
        )
        _audit(conn, user, "VALIDATE", None, {**scope.model_dump(), "validated_ids": [r["id"] for r in validated]})
    return {"validated_count": len(validated)}
