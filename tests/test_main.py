"""
Tests unitaires pour l'API FastAPI.
Utilisés par Jenkins à l'étape 'Unit Tests'.
"""
import pytest
from fastapi.testclient import TestClient
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
from main import app

client = TestClient(app)


class TestSante:
    def test_root_retourne_200(self):
        response = client.get("/")
        assert response.status_code == 200

    def test_root_contient_status_ok(self):
        data = response = client.get("/").json()
        assert data["status"] == "ok"

    def test_health_retourne_healthy(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"

    def test_metrics_expose_prometheus(self):
        response = client.get("/metrics")
        assert response.status_code == 200
        assert "app_requests_total" in response.text


class TestItems:
    def test_liste_items_retourne_200(self):
        response = client.get("/items")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_liste_items_non_vide(self):
        response = client.get("/items")
        assert len(response.json()) >= 1

    def test_get_item_existant(self):
        response = client.get("/items/1")
        assert response.status_code == 200
        assert response.json()["id"] == 1

    def test_get_item_inexistant_retourne_404(self):
        response = client.get("/items/9999")
        assert response.status_code == 404

    def test_create_item(self):
        payload = {"name": "Clavier", "price": 79.99, "in_stock": True}
        response = client.post("/items", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Clavier"
        assert "id" in data

    def test_create_item_sans_prix_echoue(self):
        response = client.post("/items", json={"name": "PasDePrix"})
        assert response.status_code == 422  # Validation Pydantic

    def test_delete_item(self):
        # Créer d'abord
        item_id = client.post("/items", json={"name": "Temp", "price": 1.0}).json()["id"]
        # Supprimer
        response = client.delete(f"/items/{item_id}")
        assert response.status_code == 200
        # Vérifier disparu
        assert client.get(f"/items/{item_id}").status_code == 404
