"""Integration tests: Reports.

Tests for /api/v1/reports/:
  - Today's report
  - Dashboard
  - Stock report
  - Movements report
"""

import pytest


@pytest.mark.integration
class TestReportEndpoints:
    """Report read-only endpoints via RPCs."""

    def test_report_today(self, integration_client, tenant_headers):
        r = integration_client.get("/api/v1/reports/today", headers=tenant_headers)
        assert r.status_code == 200

    def test_dashboard(self, integration_client, tenant_headers):
        r = integration_client.get("/api/v1/reports/dashboard", headers=tenant_headers)
        assert r.status_code == 200

    def test_stock_report(self, integration_client, tenant_headers):
        r = integration_client.get("/api/v1/reports/stock", headers=tenant_headers)
        assert r.status_code == 200

    def test_movements_report(self, integration_client, tenant_headers):
        r = integration_client.get("/api/v1/reports/movements", headers=tenant_headers)
        assert r.status_code == 200

    def test_reports_return_valid_json(self, integration_client, tenant_headers):
        """All report endpoints should return parseable JSON."""
        endpoints = ["/today", "/dashboard", "/stock", "/movements"]
        for ep in endpoints:
            r = integration_client.get(f"/api/v1/reports{ep}", headers=tenant_headers)
            if r.status_code == 200:
                # Should not raise
                r.json()


@pytest.mark.integration
class TestReportAuthGuards:
    """Reports are in private router but need tenant context."""

    def test_reports_without_tenant(self, integration_client, auth_session):
        r = integration_client.get(
            "/api/v1/reports/today",
            headers=auth_session["headers"],
        )
        assert r.status_code == 400
