"""Algorithme de répartition : contrat de la route, pas la qualité de l'algorithme.

On vérifie ici les invariants que tout algorithme doit respecter :
volumes jamais dépassés, affectations MANUAL conservées, run tracé.
"""
import pytest

from conftest import assert_error, assign, sql


def _generate(world, **extra):
    body = {"academic_year_id": world.year_id, "algorithm": "GREEDY", **extra}
    return world.api("manager").post("/assignments/generate", json=body)


def _count_assignments(world):
    return sql("SELECT COUNT(*) AS n FROM service_assignments sa JOIN subject_volumes sv ON sv.id = sa.subject_volume_id "
               "WHERE sv.subject_id = %s", (world.subject_id,))[0]["n"]


def test_dry_run_par_defaut_n_ecrit_rien(world):
    r = _generate(world)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["run"]["dry_run"] is True
    assert body["run"]["algorithm"] == "GREEDY"
    assert body["run"]["duration_ms"] >= 0
    assert _count_assignments(world) == 0


def test_la_proposition_respecte_les_volumes(world):
    body = _generate(world).json()
    per_key = {}
    for a in body["assignments"]:
        key = (a["subject_volume_id"], a.get("group_id"))
        per_key[key] = per_key.get(key, 0) + a["assigned_hours"]
    assert per_key.get((world.cm_volume_id, None), 0) <= 20
    for g in world.td_groups:
        assert per_key.get((world.td_volume_id, g), 0) <= 10


def test_ecriture_cree_des_drafts_algorithm(world):
    r = _generate(world, dry_run=False)
    assert r.status_code == 200, r.text
    run_id = r.json()["run"]["id"]
    rows = sql("SELECT status, source, run_id FROM service_assignments sa JOIN subject_volumes sv "
               "ON sv.id = sa.subject_volume_id WHERE sv.subject_id = %s", (world.subject_id,))
    assert rows, "aucune affectation écrite"
    assert all(r["status"] == "DRAFT" and r["source"] == "ALGORITHM" and r["run_id"] == run_id for r in rows)


def test_les_affectations_manuelles_sont_conservees(world):
    manual_id = assign(world, "teacher", world.cm_volume_id, 20).json()["id"]
    _generate(world, dry_run=False)
    _generate(world, dry_run=False)  # relancer remplace les ALGORITHM, jamais les MANUAL
    rows = sql("SELECT source FROM service_assignments WHERE id = %s", (manual_id,))
    assert rows and rows[0]["source"] == "MANUAL"
    cm_total = sql("SELECT COALESCE(SUM(assigned_hours), 0) AS h FROM service_assignments "
                   "WHERE subject_volume_id = %s", (world.cm_volume_id,))[0]["h"]
    assert float(cm_total) == pytest.approx(20)


def test_run_dans_l_historique(world):
    run_id = _generate(world).json()["run"]["id"]
    manager = world.api("manager")
    assert run_id in [r["id"] for r in manager.get("/assignments/runs",
                                                   params={"academic_year_id": world.year_id}).json()]
    assert manager.get(f"/assignments/runs/{run_id}").json()["id"] == run_id


def test_algorithme_inconnu_422(world):
    assert_error(_generate(world, algorithm="LLM"), 422)


def test_run_inconnu_404(world):
    assert_error(world.api("manager").get("/assignments/runs/999999999"), 404)
