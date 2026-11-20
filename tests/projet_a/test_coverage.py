"""Couverture : heures à couvrir (prévues x nombre de groupes) vs heures affectées."""
import pytest

from conftest import assert_error, assign, cover_everything


def _by_type(rows):
    return {c["session_type"]: c for c in rows}


def test_couverture_initiale(world):
    r = world.api("manager").get(f"/subjects/{world.subject_id}/coverage")
    assert r.status_code == 200, r.text
    cov = _by_type(r.json())
    assert cov["CM"]["required_hours"] == pytest.approx(20)   # une fois pour la promo
    assert cov["TD"]["group_count"] == 2
    assert cov["TD"]["required_hours"] == pytest.approx(20)   # 10 h x 2 groupes
    assert cov["TD"]["remaining_hours"] == pytest.approx(20)


def test_couverture_apres_affectation(world):
    assign(world, "teacher", world.td_volume_id, 10, world.td_groups[0])
    cov = _by_type(world.api("manager").get(f"/subjects/{world.subject_id}/coverage").json())
    assert cov["TD"]["assigned_hours"] == pytest.approx(10)
    assert cov["TD"]["remaining_hours"] == pytest.approx(10)


def test_couverture_annuelle_only_uncovered(world):
    manager = world.api("manager")
    params = {"academic_year_id": world.year_id, "only_uncovered": True}
    assert len(manager.get("/coverage", params=params).json()) == 2

    cover_everything(world)
    assert manager.get("/coverage", params=params).json() == []


def test_couverture_reservee_au_gestionnaire(world):
    assert_error(world.api("teacher").get(f"/subjects/{world.subject_id}/coverage"), 403)


def test_ue_inconnue_404(world):
    assert_error(world.api("manager").get("/subjects/999999999/coverage"), 404)
