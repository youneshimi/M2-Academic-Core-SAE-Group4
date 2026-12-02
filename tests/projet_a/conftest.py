"""Tests d'acceptation du projet A — fixtures communes.

Ces tests vérifient le contrat docs/openapi-projet-A.yaml (H-005) en boîte noire :
ils appellent l'API par HTTP et préparent les données directement en base,
pour ne dépendre que des routes du projet A (et du login).

Variables d'environnement :
    API_URL       (défaut http://localhost:8000)
    DATABASE_URL  (défaut postgresql://sae:sae@localhost:5432/sae)
"""
import os
import uuid
from dataclasses import dataclass, field

import httpx
import psycopg
import pytest
from psycopg.rows import dict_row

API_URL = os.getenv("API_URL", "http://localhost:8000")
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://sae:sae@localhost:5432/sae")
PASSWORD = "Test1234!"

# --- Hypothèse sur le contrat d'authentification (H-003) -------------------
# À ajuster ici seulement si le contrat validé diffère.
LOGIN_PATH = "/auth/login"
LOGIN_FIELDS = ("email", "password")
TOKEN_FIELD = "access_token"


# ---------------------------------------------------------------------------
# Accès base et API
# ---------------------------------------------------------------------------
def sql(query: str, params: tuple = ()) -> list[dict]:
    with psycopg.connect(DATABASE_URL, row_factory=dict_row, autocommit=True) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall() if cur.description else []


def sql_one(query: str, params: tuple = ()) -> dict:
    rows = sql(query, params)
    assert rows, f"aucune ligne pour : {query}"
    return rows[0]


@pytest.fixture(scope="session", autouse=True)
def _api_and_db_up():
    try:
        httpx.get(f"{API_URL}/health", timeout=5).raise_for_status()
    except Exception as exc:  # noqa: BLE001
        pytest.exit(f"API injoignable sur {API_URL} ({exc}). Lancer : docker compose up", returncode=2)
    try:
        sql("SELECT 1 FROM service_assignments LIMIT 1")
    except Exception as exc:  # noqa: BLE001
        pytest.exit(f"Schéma du projet A absent ({exc}). Recréer la base : docker compose down -v && docker compose up",
                    returncode=2)


class Api:
    """Client HTTP authentifié pour un utilisateur donné (ou anonyme)."""

    def __init__(self, token: str | None = None):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        self.client = httpx.Client(base_url=API_URL, headers=headers, timeout=30)

    def __getattr__(self, name):  # get, post, put, delete…
        return getattr(self.client, name)


def login(email: str) -> Api:
    r = httpx.post(f"{API_URL}{LOGIN_PATH}", json=dict(zip(LOGIN_FIELDS, (email, PASSWORD))), timeout=10)
    assert r.status_code == 200, f"login impossible pour {email} : {r.status_code} {r.text}"
    return Api(r.json()[TOKEN_FIELD])


# ---------------------------------------------------------------------------
# Jeu de données isolé
# ---------------------------------------------------------------------------
@dataclass
class World:
    """Une année, une filière, une UE (CM 20 h + TD 10 h, 2 groupes de TD) et des utilisateurs."""

    tag: str
    department_id: int = 0
    year_id: int = 0
    program_id: int = 0
    subject_id: int = 0
    cm_volume_id: int = 0
    td_volume_id: int = 0
    td_groups: list[int] = field(default_factory=list)
    users: dict[str, dict] = field(default_factory=dict)  # clé -> {id, email}
    _apis: dict[str, Api] = field(default_factory=dict)

    def api(self, who: str) -> Api:
        if who not in self._apis:
            self._apis[who] = login(self.users[who]["email"])
        return self._apis[who]

    def uid(self, who: str) -> int:
        return self.users[who]["id"]


def _create_user(tag: str, key: str, role: str, profile: dict | None, department_id: int) -> dict:
    email = f"{key}.{tag}@test.local"
    u = sql_one(
        "INSERT INTO users (last_name, first_name, email, password_hash) "
        "VALUES (%s, %s, %s, crypt(%s, gen_salt('bf'))) RETURNING id",
        (key.capitalize(), "Test", email, PASSWORD),
    )
    sql("INSERT INTO user_roles (user_id, role_id) SELECT %s, id FROM roles WHERE code = %s", (u["id"], role))
    if profile is not None:
        sql(
            "INSERT INTO teacher_profiles (user_id, department_id, status, reference_hours, max_extra_hours) "
            "VALUES (%s, %s, %s, %s, %s)",
            (u["id"], department_id, profile["status"], profile["reference_hours"], profile["max_extra_hours"]),
        )
    return {"id": u["id"], "email": email}


@pytest.fixture
def world():
    tag = uuid.uuid4().hex[:8]
    w = World(tag=tag)
    w.department_id = sql_one(
        "INSERT INTO departments (code, name) VALUES (%s, %s) RETURNING id", (f"T{tag}", f"Dept test {tag}")
    )["id"]
    # Années distinctes par test : label unique, dates arbitraires
    w.year_id = sql_one(
        "INSERT INTO academic_years (label, start_date, end_date) VALUES (%s, '2026-09-01', '2027-08-31') RETURNING id",
        (f"Y{tag}",),
    )["id"]
    sem = sql_one(
        "INSERT INTO semesters (label, academic_year_id, start_date, end_date) "
        "VALUES ('S1', %s, '2026-09-01', '2027-01-31') RETURNING id",
        (w.year_id,),
    )["id"]
    w.program_id = sql_one(
        "INSERT INTO programs (name, level, department_id) VALUES (%s, 'M2', %s) RETURNING id",
        (f"Prog {tag}", w.department_id),
    )["id"]
    w.subject_id = sql_one(
        "INSERT INTO subjects (code, title, program_id, semester_id) VALUES ('UE1', 'Algorithmique', %s, %s) RETURNING id",
        (w.program_id, sem),
    )["id"]
    w.cm_volume_id = sql_one(
        "INSERT INTO subject_volumes (subject_id, session_type_id, planned_hours) "
        "SELECT %s, id, 20 FROM session_types WHERE code = 'CM' RETURNING id",
        (w.subject_id,),
    )["id"]
    w.td_volume_id = sql_one(
        "INSERT INTO subject_volumes (subject_id, session_type_id, planned_hours) "
        "SELECT %s, id, 10 FROM session_types WHERE code = 'TD' RETURNING id",
        (w.subject_id,),
    )["id"]
    w.td_groups = [
        sql_one(
            "INSERT INTO groups (name, group_type, program_id, academic_year_id) VALUES (%s, 'TD', %s, %s) RETURNING id",
            (name, w.program_id, w.year_id),
        )["id"]
        for name in ("TD1", "TD2")
    ]

    mcf = {"status": "MCF", "reference_hours": 192, "max_extra_hours": 0}
    w.users = {
        "admin": _create_user(tag, "admin", "ADMIN", None, w.department_id),
        "manager": _create_user(tag, "manager", "MANAGER", None, w.department_id),
        "teacher": _create_user(tag, "teacher", "TEACHER", mcf, w.department_id),
        "teacher2": _create_user(tag, "teacher2", "TEACHER", mcf, w.department_id),
        # Petit quota pour provoquer un sur-service
        "small": _create_user(tag, "small", "TEACHER",
                              {"status": "VACATAIRE", "reference_hours": 10, "max_extra_hours": 0}, w.department_id),
        "noprofile": _create_user(tag, "noprofile", "TEACHER", None, w.department_id),
        "student": _create_user(tag, "student", "STUDENT", None, w.department_id),
    }

    yield w

    for api in w._apis.values():
        api.client.close()
    ids = [u["id"] for u in w.users.values()]
    sql("DELETE FROM programs WHERE id = %s", (w.program_id,))          # UE, volumes, vœux, affectations, groupes
    sql("DELETE FROM academic_years WHERE id = %s", (w.year_id,))       # semestres, runs
    sql("DELETE FROM audit_logs WHERE actor_user_id = ANY(%s)", (ids,))
    sql("DELETE FROM users WHERE id = ANY(%s)", (ids,))
    sql("DELETE FROM departments WHERE id = %s OR code LIKE %s", (w.department_id, f"%{tag}%"))


# ---------------------------------------------------------------------------
# Raccourcis
# ---------------------------------------------------------------------------
def assert_error(response: httpx.Response, status: int, code: str | None = None):
    assert response.status_code == status, f"attendu {status}, reçu {response.status_code} : {response.text}"
    if code is not None:
        body = response.json()
        assert body.get("code") == code, f"code d'erreur attendu {code}, reçu : {body}"


def assign(w: World, teacher: str, volume_id: int, hours: float, group_id: int | None = None) -> httpx.Response:
    return w.api("manager").post(
        "/assignments",
        json={"teacher_id": w.uid(teacher), "subject_volume_id": volume_id, "group_id": group_id,
              "assigned_hours": hours},
    )


def cover_everything(w: World):
    """Couvre toute l'UE : CM 20 h + TD 10 h pour chacun des 2 groupes."""
    for r in (
        assign(w, "teacher", w.cm_volume_id, 20),
        assign(w, "teacher", w.td_volume_id, 10, w.td_groups[0]),
        assign(w, "teacher2", w.td_volume_id, 10, w.td_groups[1]),
    ):
        assert r.status_code == 201, r.text
