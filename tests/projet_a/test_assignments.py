"""Affectations : règles de quotas, cycle DRAFT -> VALIDATED, traçabilité."""
import pytest

from conftest import assert_error, assign, cover_everything, sql


def test_creation_manuelle(world):
    r = assign(world, "teacher", world.cm_volume_id, 20)
    assert r.status_code == 201, r.text
    a = r.json()
    assert a["status"] == "DRAFT"
    assert a["source"] == "MANUAL"
    assert a["run_id"] is None
    assert a["hetd_hours"] == pytest.approx(30)
    assert a.get("warnings", []) == []


def test_depassement_du_volume_bloquant(world):
    # Le CM demande 20 h au total
    assert assign(world, "teacher", world.cm_volume_id, 15).status_code == 201
    assert_error(assign(world, "teacher2", world.cm_volume_id, 6), 409, "VOLUME_EXCEEDED")


def test_td_compte_par_groupe(world):
    # 10 h de TD par groupe : 10 h sur chaque groupe passent, 1 h de plus sur un groupe non
    assert assign(world, "teacher", world.td_volume_id, 10, world.td_groups[0]).status_code == 201
    assert assign(world, "teacher2", world.td_volume_id, 10, world.td_groups[1]).status_code == 201
    assert_error(assign(world, "small", world.td_volume_id, 1, world.td_groups[0]), 409, "VOLUME_EXCEEDED")


def test_sur_service_alerte_sans_bloquer(world):
    # "small" a 10 HETD de référence : 20 h de CM = 30 HETD
    r = assign(world, "small", world.cm_volume_id, 20)
    assert r.status_code == 201, r.text
    assert "TEACHER_OVER_SERVICE" in [w["code"] for w in r.json()["warnings"]]


def test_doublon_409(world):
    assert assign(world, "teacher", world.cm_volume_id, 5).status_code == 201
    assert_error(assign(world, "teacher", world.cm_volume_id, 5), 409)


def test_volume_inconnu_404(world):
    assert_error(assign(world, "teacher", 999999999, 5), 404)


def test_heures_invalides_422(world):
    assert_error(assign(world, "teacher", world.cm_volume_id, 0), 422)


def test_modifier_et_supprimer_un_draft(world):
    aid = assign(world, "teacher", world.cm_volume_id, 10).json()["id"]
    manager = world.api("manager")

    r = manager.put(f"/assignments/{aid}", json={"teacher_id": world.uid("teacher"),
                                                 "subject_volume_id": world.cm_volume_id, "assigned_hours": 12})
    assert r.status_code == 200 and r.json()["assigned_hours"] == pytest.approx(12)
    assert manager.delete(f"/assignments/{aid}").status_code == 204


def test_filtres(world):
    cover_everything(world)
    manager = world.api("manager")
    r = manager.get("/assignments", params={"academic_year_id": world.year_id, "group_id": world.td_groups[1]})
    assert [a["teacher_id"] for a in r.json()] == [world.uid("teacher2")]

    r = manager.get("/assignments", params={"academic_year_id": world.year_id, "teacher_id": world.uid("teacher")})
    assert len(r.json()) == 2


def test_enseignant_ne_voit_que_ses_affectations(world):
    cover_everything(world)
    r = world.api("teacher2").get("/assignments", params={"academic_year_id": world.year_id})
    assert r.status_code == 200
    assert {a["teacher_id"] for a in r.json()} == {world.uid("teacher2")}


def test_trace_dans_audit_logs(world):
    aid = assign(world, "teacher", world.cm_volume_id, 10).json()["id"]
    rows = sql("SELECT actor_user_id FROM audit_logs WHERE entity = 'service_assignments' AND entity_id = %s",
               (aid,))
    assert rows and rows[0]["actor_user_id"] == world.uid("manager")


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
def test_validation_refusee_si_heures_non_couvertes(world):
    assign(world, "teacher", world.cm_volume_id, 20)  # TD non couvert
    r = world.api("manager").post("/assignments/validate", json={"academic_year_id": world.year_id})
    assert_error(r, 409, "UNCOVERED_HOURS")


def test_validation_puis_verrouillage(world):
    cover_everything(world)
    manager = world.api("manager")

    r = manager.post("/assignments/validate", json={"academic_year_id": world.year_id})
    assert r.status_code == 200, r.text
    assert r.json()["validated_count"] == 3

    validated = manager.get("/assignments", params={"academic_year_id": world.year_id, "status": "VALIDATED"}).json()
    assert len(validated) == 3
    assert all(a["validated_at"] and a["validated_by"] == world.uid("manager") for a in validated)

    aid = validated[0]["id"]
    assert_error(manager.delete(f"/assignments/{aid}"), 409, "NOT_DRAFT")
    assert_error(assign(world, "small", world.cm_volume_id, 1), 409)  # année validée (ou volume plein)


def test_devalidation_par_admin(world):
    cover_everything(world)
    world.api("manager").post("/assignments/validate", json={"academic_year_id": world.year_id})

    r = world.api("admin").post("/assignments/unvalidate", json={"academic_year_id": world.year_id})
    assert r.status_code == 200 and r.json()["unvalidated_count"] == 3
    statuses = {a["status"] for a in world.api("manager").get(
        "/assignments", params={"academic_year_id": world.year_id}).json()}
    assert statuses == {"DRAFT"}
