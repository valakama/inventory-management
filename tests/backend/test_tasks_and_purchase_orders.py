"""
Tests for task and purchase order API endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def restore_in_memory_state():
    """Both resources live in module-level lists: restore them so tests stay independent."""
    tasks_before = list(main.tasks)
    pos_before = list(main.purchase_orders)
    yield
    main.tasks[:] = tasks_before
    main.purchase_orders[:] = pos_before


def make_po_payload(backlog_item_id, **overrides):
    payload = {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "Acme Supply",
        "quantity": 350,
        "unit_cost": 12.5,
        "expected_delivery_date": "2025-11-15",
        "notes": "Rush order",
    }
    payload.update(overrides)
    return payload


class TestTaskEndpoints:
    """Test suite for task endpoints."""

    def test_get_tasks_empty_by_default(self, client):
        """Test that the task list is a list and starts without API tasks."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_task(self, client):
        """Test creating a task."""
        response = client.post(
            "/api/tasks",
            json={"title": "  Review stock  ", "priority": "high", "dueDate": "2025-10-08"},
        )
        assert response.status_code == 201

        task = response.json()
        assert isinstance(task["id"], int)
        assert task["title"] == "Review stock"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2025-10-08"
        assert task["status"] == "pending"

    def test_task_ids_do_not_collide_with_mock_tasks(self, client):
        """Test that API task ids stay above the client-side mock task ids (1-4)."""
        task = client.post("/api/tasks", json={"title": "A", "dueDate": "2025-10-08"}).json()
        assert task["id"] >= 100

    def test_get_tasks_newest_first(self, client):
        """Test that tasks are returned newest first."""
        first = client.post("/api/tasks", json={"title": "First", "dueDate": "2025-10-08"}).json()
        second = client.post("/api/tasks", json={"title": "Second", "dueDate": "2025-10-09"}).json()

        data = client.get("/api/tasks").json()
        assert [t["id"] for t in data] == [second["id"], first["id"]]

    def test_create_task_validation(self, client):
        """Test that invalid task payloads are rejected."""
        assert client.post("/api/tasks", json={"title": "", "dueDate": "2025-10-08"}).status_code == 422
        assert client.post("/api/tasks", json={"title": "x"}).status_code == 422
        bad_priority = {"title": "x", "priority": "urgent", "dueDate": "2025-10-08"}
        assert client.post("/api/tasks", json=bad_priority).status_code == 422

    def test_toggle_task(self, client):
        """Test toggling a task back and forth."""
        task = client.post("/api/tasks", json={"title": "A", "dueDate": "2025-10-08"}).json()

        response = client.patch(f"/api/tasks/{task['id']}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"

        response = client.patch(f"/api/tasks/{task['id']}")
        assert response.json()["status"] == "pending"

    def test_delete_task(self, client):
        """Test deleting a task."""
        task = client.post("/api/tasks", json={"title": "A", "dueDate": "2025-10-08"}).json()

        assert client.delete(f"/api/tasks/{task['id']}").status_code == 200
        assert client.get("/api/tasks").json() == []

    def test_toggle_and_delete_nonexistent_task(self, client):
        """Test that unknown task ids return 404."""
        for response in (client.patch("/api/tasks/99999"), client.delete("/api/tasks/99999")):
            assert response.status_code == 404
            assert "not found" in response.json()["detail"].lower()


class TestPurchaseOrderEndpoints:
    """Test suite for purchase order endpoints."""

    @pytest.fixture
    def backlog_item_id(self, client):
        return client.get("/api/backlog").json()[0]["id"]

    def test_backlog_items_start_without_purchase_order(self, client):
        """Test that backlog items expose purchase order fields, empty by default."""
        for item in client.get("/api/backlog").json():
            assert item["has_purchase_order"] is False
            assert item["purchase_order_id"] is None

    def test_create_purchase_order(self, client, backlog_item_id):
        """Test creating a purchase order for a backlog item."""
        response = client.post("/api/purchase-orders", json=make_po_payload(backlog_item_id))
        assert response.status_code == 201

        po = response.json()
        assert po["id"].startswith("PO-")
        assert po["backlog_item_id"] == backlog_item_id
        assert po["supplier_name"] == "Acme Supply"
        assert po["quantity"] == 350
        assert po["unit_cost"] == 12.5
        assert po["status"] == "Pending"
        assert po["notes"] == "Rush order"
        assert "-" in po["created_date"]

    def test_created_purchase_order_is_linked_from_backlog(self, client, backlog_item_id):
        """Test that /api/backlog reflects the new purchase order."""
        po = client.post("/api/purchase-orders", json=make_po_payload(backlog_item_id)).json()

        item = next(i for i in client.get("/api/backlog").json() if i["id"] == backlog_item_id)
        assert item["has_purchase_order"] is True
        assert item["purchase_order_id"] == po["id"]

    def test_get_purchase_order_by_backlog_item(self, client, backlog_item_id):
        """Test fetching a purchase order by its backlog item id."""
        po = client.post("/api/purchase-orders", json=make_po_payload(backlog_item_id)).json()

        response = client.get(f"/api/purchase-orders/{backlog_item_id}")
        assert response.status_code == 200
        assert response.json() == po

    def test_get_nonexistent_purchase_order(self, client, backlog_item_id):
        """Test fetching a purchase order for an item that has none."""
        response = client.get(f"/api/purchase-orders/{backlog_item_id}")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_purchase_order_unknown_backlog_item(self, client):
        """Test that an unknown backlog item is rejected."""
        response = client.post("/api/purchase-orders", json=make_po_payload("does-not-exist"))
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_duplicate_purchase_order(self, client, backlog_item_id):
        """Test that a backlog item can only have one purchase order."""
        payload = make_po_payload(backlog_item_id)
        assert client.post("/api/purchase-orders", json=payload).status_code == 201

        response = client.post("/api/purchase-orders", json=payload)
        assert response.status_code == 400
        assert "already exists" in response.json()["detail"]

    @pytest.mark.parametrize("overrides", [{"quantity": 0}, {"quantity": -5}, {"unit_cost": -1}])
    def test_create_purchase_order_invalid_numbers(self, client, backlog_item_id, overrides):
        """Test that non-positive quantities and negative costs are rejected."""
        response = client.post("/api/purchase-orders", json=make_po_payload(backlog_item_id, **overrides))
        assert response.status_code == 400

    def test_create_purchase_order_missing_fields(self, client, backlog_item_id):
        """Test that a payload without a supplier is rejected."""
        payload = make_po_payload(backlog_item_id)
        del payload["supplier_name"]
        assert client.post("/api/purchase-orders", json=payload).status_code == 422
