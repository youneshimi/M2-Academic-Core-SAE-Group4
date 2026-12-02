"""Contrôle d'accès : jeton obligatoire et rôles par route (x-required-roles)."""
import pytest

from conftest import Api, assert_error


@pytest.mark.parametrize("method,path", [
    ("get", "/departments"),
    ("get", "/teachers"),
    ("get", "/wishes"),
    ("get", "/assignments"),
    ("get", "/assignments/runs"),
])
def test_sans_jeton_401(world, method, path):
    assert_error(getattr(Api(), method)(path), 401)


def test_jeton_invalide_401(world):
    assert_error(Api("pas-un-jwt").get("/assignments"), 401)


@pytest.mark.parametrize("who,method,path,body", [
    ("teacher", "post", "/assignments", {"teacher_id": 1, "subject_volume_id": 1, "assigned_hours": 1}),
    ("teacher", "get", "/teachers", None),
    ("teacher", "post", "/assignments/generate", {"academic_year_id": 1, "algorithm": "GREEDY"}),
    ("student", "get", "/wishes", None),
    ("manager", "post", "/departments", {"code": "X", "name": "X"}),
    ("manager", "post", "/assignments/unvalidate", {"academic_year_id": 1}),
])
def test_role_insuffisant_403(world, who, method, path, body):
    api = world.api(who)
    r = api.get(path) if body is None else getattr(api, method)(path, json=body)
    assert_error(r, 403)
