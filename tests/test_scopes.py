# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Tests for scope checking."""

from tools.scopes import ScopeChecker


class TestScopeChecker:
    """Tests for tool-level scope checking."""

    def test_wildcard_allows_all(self):
        checker = ScopeChecker(scopes=['*'])
        assert checker.check('run_ppl', {'dataviewId': 'logs-*'})
        assert checker.check('CreateSavedObjectTool', {'type': 'dashboard'})

    def test_specific_scope_allows_match(self):
        checker = ScopeChecker(scopes=['ppl:query:logs-*'])
        assert checker.check('run_ppl', {'dataviewId': 'logs-*'})

    def test_specific_scope_denies_mismatch(self):
        checker = ScopeChecker(scopes=['ppl:query:logs-*'])
        assert not checker.check('run_ppl', {'dataviewId': 'metrics-*'})

    def test_read_scope_allows_read(self):
        checker = ScopeChecker(scopes=['saved_objects:read:*'])
        assert checker.check('ListSavedObjectsTool', {'type': 'dashboard'})
        assert checker.check('GetSavedObjectTool', {'type': 'visualization'})

    def test_read_scope_denies_write(self):
        checker = ScopeChecker(scopes=['saved_objects:read:*'])
        assert not checker.check('CreateSavedObjectTool', {'type': 'dashboard'})

    def test_write_scope_for_specific_type(self):
        checker = ScopeChecker(scopes=['saved_objects:write:dashboard'])
        assert checker.check('UpdateSavedObjectTool', {'type': 'dashboard'})
        assert not checker.check('UpdateSavedObjectTool', {'type': 'visualization'})

    def test_multiple_scopes(self):
        checker = ScopeChecker(scopes=[
            'saved_objects:read:*',
            'saved_objects:write:dashboard',
            'links:generate',
        ])
        assert checker.check('ListSavedObjectsTool', {'type': 'dashboard'})
        assert checker.check('UpdateSavedObjectTool', {'type': 'dashboard'})
        assert not checker.check('UpdateSavedObjectTool', {'type': 'visualization'})
        assert checker.check('link_discover', {})

    def test_unknown_tool_allowed(self):
        checker = ScopeChecker(scopes=['saved_objects:read:*'])
        assert checker.check('SomeUnknownTool', {})

    def test_empty_scopes_deny_all(self):
        checker = ScopeChecker(scopes=[])
        # No wildcard, no matching scope → should deny known tools
        assert not checker.check('run_ppl', {'dataviewId': 'logs-*'})

    def test_health_always_allowed(self):
        checker = ScopeChecker(scopes=['saved_objects:read:*'])
        assert checker.check('DashboardsHealthTool', {})
