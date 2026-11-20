"""Enseignants : liste, profil (upsert) et bilan de service en HETD."""
import pytest

from conftest import assert_error, assign


def test_liste_filtree_par_departement(world):
    r = world.api("manager").get("/teachers", params={"department_id": world.department_id})
    assert r.status_code == 200
    ids = {t["user_id"] for t in r.json()}
    assert {world.uid("teacher"), world.uid("teacher2"), world.uid("small")} <= ids
    assert world.uid("manager") not in ids  # pas le rôle TEACHER


def test_liste_inclut_enseignant_sans_profil(world):
    r = world.api("manager").get("/teachers")
    teacher = next(t for t in r.json() if t["user_id"] == world.uid("noprofile"))
    assert teacher["profile"] is None


def test_profil_upsert(world):
    manager, uid = world.api("manager"), world.uid("noprofile")
    body = {"department_id": world.department_id, "status": "ATER", "reference_hours": 96}

    r = manager.put(f"/teachers/{uid}/profile", json=body)
    assert r.status_code == 201, r.text
    assert r.json()["reference_hours"] == 96 and r.json()["max_extra_hours"] == 0

    r = manager.put(f"/teachers/{uid}/profile", json={**body, "reference_hours": 128})
    assert r.status_code == 200 and r.json()["reference_hours"] == 128


def test_profil_statut_invalide_422(world):
    r = world.api("manager").put(f"/teachers/{world.uid('noprofile')}/profile", json={"status": "ROI"})
    assert_error(r, 422)


def test_profil_pour_non_enseignant_422(world):
    r = world.api("manager").put(f"/teachers/{world.uid('student')}/profile", json={"status": "MCF"})
    assert_error(r, 422)


def test_enseignant_lit_son_profil_mais_pas_celui_des_autres(world):
    teacher = world.api("teacher")
    assert teacher.get(f"/teachers/{world.uid('teacher')}/profile").status_code == 200
    assert_error(teacher.get(f"/teachers/{world.uid('teacher2')}/profile"), 403)


def test_bilan_de_service_hetd(world):
    # 20 h de CM (x1,5 = 30 HETD) + 10 h de TD (x1 = 10 HETD) = 40 HETD
    assert assign(world, "teacher", world.cm_volume_id, 20).status_code == 201
    assert assign(world, "teacher", world.td_volume_id, 10, world.td_groups[0]).status_code == 201

    r = world.api("teacher").get(f"/teachers/{world.uid('teacher')}/service",
                                 params={"academic_year_id": world.year_id})
    assert r.status_code == 200, r.text
    s = r.json()
    assert s["assigned_hours"] == pytest.approx(30)
    assert s["hetd_hours"] == pytest.approx(40)
    assert s["reference_hours"] == pytest.approx(192)
    assert s["delta_hours"] == pytest.approx(-152)
    assert s["service_status"] == "UNDER"


def test_bilan_sans_annee_422(world):
    assert_error(world.api("manager").get(f"/teachers/{world.uid('teacher')}/service"), 422)
