"""E2E fixtures for flow tests."""

import pytest


@pytest.fixture(scope="module")
def flow_state():
    """Mutable dict shared across test methods in order.

    Stores IDs created during the flow so subsequent steps can reference them.
    Keys populated during the flow:
      - store_tenant_id
      - supply_id, product_id, table_id
      - order_id
      - user_id
    """
    return {}
