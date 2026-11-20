"""Départements : référentiel lisible par tous, modifiable par ADMIN."""
from conftest import assert_error


def test_liste_contient_le_departement(world):
    r = world.api("teacher").get("/departments")
    assert r.status_code == 200
    assert world.department_id in [d["id"] for d in r.json()]


def test_crud_admin(world):
    admin = world.api("admin")
    code = f"N{world.tag}"

    r = admin.post("/departments", json={"code": code, "name": "Nouveau"})
    assert r.status_code == 201, r.text
    dep = r.json()
    assert dep["code"] == code and dep["name"] == "Nouveau" and isinstance(dep["id"], int)

    r = admin.put(f"/departments/{dep['id']}", json={"code": code, "name": "Renommé"})
    assert r.status_code == 200 and r.json()["name"] == "Renommé"

    assert admin.get(f"/departments/{dep['id']}").json()["name"] == "Renommé"

    assert admin.delete(f"/departments/{dep['id']}").status_code == 204
    assert_error(admin.get(f"/departments/{dep['id']}"), 404)


def test_code_en_double_409(world):
    assert_error(world.api("admin").post("/departments", json={"code": f"T{world.tag}", "name": "Doublon"}), 409)


def test_donnees_invalides_422(world):
    assert_error(world.api("admin").post("/departments", json={"name": "Sans code"}), 422)


def test_inconnu_404(world):
    assert_error(world.api("admin").get("/departments/999999999"), 404)
