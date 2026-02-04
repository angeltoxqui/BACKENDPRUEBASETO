# Integration tests for authentication module

# Import all test classes for easy discovery
from .test_auth_flows import (
    TestAuthRegistrationFlow,
    TestAuthLoginFlow,
    TestTokenRefreshFlow,
)
from .test_edge_functions import TestEdgeFunctionIntegration, TestRPCFunctionIntegration
from .test_fastapi_auth import TestFastAPIAuthIntegration

__all__ = [
    "TestAuthRegistrationFlow",
    "TestAuthLoginFlow",
    "TestTokenRefreshFlow",
    "TestEdgeFunctionIntegration",
    "TestRPCFunctionIntegration",
    "TestFastAPIAuthIntegration",
]
