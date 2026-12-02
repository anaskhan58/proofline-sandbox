def test_health_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_checks_database(client):
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json()["database"] == "ok"


def test_create_and_fetch_item(client):
    created = client.post("/items", json={"name": "widget", "description": "blue"})
    assert created.status_code == 201
    item_id = created.json()["id"]

    fetched = client.get(f"/items/{item_id}")
    assert fetched.status_code == 200
    assert fetched.json() == {"id": item_id, "name": "widget", "description": "blue"}


def test_list_items(client):
    client.post("/items", json={"name": "a"})
    client.post("/items", json={"name": "b"})
    names = [item["name"] for item in client.get("/items").json()]
    assert names == ["a", "b"]


def test_missing_item_returns_404(client):
    assert client.get("/items/999").status_code == 404


def test_empty_name_is_rejected(client):
    assert client.post("/items", json={"name": ""}).status_code == 422
