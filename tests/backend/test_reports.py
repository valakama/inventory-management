"""
Tests for report API endpoints (quarterly and monthly trends).
"""
import pytest


class TestReportsEndpoints:
    """Test suite for report endpoints."""

    def test_quarterly_totals_match_orders(self, client):
        """Test that unfiltered quarterly reports account for every order."""
        orders = client.get("/api/orders").json()
        data = client.get("/api/reports/quarterly").json()

        assert len(data) > 0
        assert sum(q["total_orders"] for q in data) == len(orders)
        assert abs(sum(q["total_revenue"] for q in data) - sum(o["total_value"] for o in orders)) < 0.01
        assert [q["quarter"] for q in data] == sorted(q["quarter"] for q in data)

    def test_quarterly_structure(self, client):
        """Test that quarterly rows have the fields the Reports page uses."""
        for q in client.get("/api/reports/quarterly").json():
            for field in ("quarter", "total_orders", "total_revenue", "avg_order_value", "fulfillment_rate"):
                assert field in q
            assert 0 <= q["fulfillment_rate"] <= 100

    def test_monthly_trends_totals_match_orders(self, client):
        """Test that unfiltered monthly trends account for every order."""
        orders = client.get("/api/orders").json()
        data = client.get("/api/reports/monthly-trends").json()

        assert sum(m["order_count"] for m in data) == len(orders)
        assert abs(sum(m["revenue"] for m in data) - sum(o["total_value"] for o in orders)) < 0.01
        assert [m["month"] for m in data] == sorted(m["month"] for m in data)

    @pytest.mark.parametrize("filters", [
        "warehouse=Tokyo",
        "category=sensors",
        "status=Delivered",
        "month=2025-03",
        "warehouse=London&status=delivered&month=Q2-2025",
    ])
    def test_reports_follow_the_same_filters_as_orders(self, client, filters):
        """Test that both reports aggregate exactly the orders /api/orders returns for the same filters."""
        orders = client.get(f"/api/orders?{filters}").json()

        quarterly = client.get(f"/api/reports/quarterly?{filters}").json()
        monthly = client.get(f"/api/reports/monthly-trends?{filters}").json()

        assert sum(q["total_orders"] for q in quarterly) == len(orders)
        assert sum(m["order_count"] for m in monthly) == len(orders)
        expected_revenue = sum(o["total_value"] for o in orders)
        assert abs(sum(q["total_revenue"] for q in quarterly) - expected_revenue) < 0.01
        assert abs(sum(m["revenue"] for m in monthly) - expected_revenue) < 0.01

    def test_filters_actually_narrow_results(self, client):
        """Test that a filter changes the result (guards against ignored query params)."""
        all_monthly = client.get("/api/reports/monthly-trends").json()
        march = client.get("/api/reports/monthly-trends?month=2025-03").json()

        assert [m["month"] for m in march] in ([], ["2025-03"])
        assert len(march) < len(all_monthly)

    def test_filter_with_no_matches_returns_empty_list(self, client):
        """Test that a filter matching nothing returns an empty list, not an error."""
        for url in ("/api/reports/quarterly", "/api/reports/monthly-trends"):
            response = client.get(f"{url}?warehouse=Nowhere")
            assert response.status_code == 200
            assert response.json() == []

    def test_delivered_status_is_case_insensitive(self, client):
        """Test that fulfillment counts delivered orders whatever the casing of the status filter."""
        lower = client.get("/api/reports/quarterly?status=delivered").json()
        title = client.get("/api/reports/quarterly?status=Delivered").json()

        assert lower == title
        assert all(q["fulfillment_rate"] == 100 for q in lower)
