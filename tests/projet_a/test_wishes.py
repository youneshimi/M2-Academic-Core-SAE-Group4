"""Vœux : saisis par l'enseignant, acceptés ou refusés par le gestionnaire."""
from conftest import assert_error


def _wish(world, who="teacher", hours=20, volume=None):
    return world.api(who).post("/wishes", json={
        "subject_volume_id": volume or world.cm_volume_id, "requested_hours": hours, "priority": 1,
    })


def test_creation_pending_pour_soi(world):
    r = _wish(world)
    assert r.status_code == 201, r.text
    w = r.json()
    assert w["status"] == "PENDING"
    assert w["teacher_id"] == world.uid("teacher")


def test_doublon_409(world):
    assert _wish(world).status_code == 201
    assert_error(_wish(world), 409, "ALREADY_EXISTS")


def test_heures_invalides_422(world):
    assert_error(_wish(world, hours=0), 422)


def test_enseignant_ne_voit_que_ses_voeux(world):
    _wish(world, "teacher")
    _wish(world, "teacher2")
    r = world.api("teacher").get("/wishes", params={"academic_year_id": world.year_id})
    assert r.status_code == 200
    assert {w["teacher_id"] for w in r.json()} == {world.uid("teacher")}


def test_gestionnaire_voit_tout(world):
    _wish(world, "teacher")
    _wish(world, "teacher2")
    r = world.api("manager").get("/wishes", params={"academic_year_id": world.year_id})
    assert {world.uid("teacher"), world.uid("teacher2")} <= {w["teacher_id"] for w in r.json()}


def test_modifier_le_voeu_d_un_autre_403(world):
    wid = _wish(world, "teacher").json()["id"]
    r = world.api("teacher2").put(f"/wishes/{wid}", json={"subject_volume_id": world.cm_volume_id,
                                                          "requested_hours": 5})
    assert_error(r, 403)


def test_cycle_accepte_puis_verrouille(world):
    wid = _wish(world).json()["id"]

    r = world.api("manager").put(f"/wishes/{wid}/status", json={"status": "ACCEPTED"})
    assert r.status_code == 200 and r.json()["status"] == "ACCEPTED"

    teacher = world.api("teacher")
    assert_error(teacher.put(f"/wishes/{wid}", json={"subject_volume_id": world.cm_volume_id,
                                                     "requested_hours": 5}), 409)
    assert_error(teacher.delete(f"/wishes/{wid}"), 409)


def test_suppression_pending(world):
    wid = _wish(world).json()["id"]
    assert world.api("teacher").delete(f"/wishes/{wid}").status_code == 204


def test_statut_invalide_422(world):
    wid = _wish(world).json()["id"]
    assert_error(world.api("manager").put(f"/wishes/{wid}/status", json={"status": "PENDING"}), 422)
