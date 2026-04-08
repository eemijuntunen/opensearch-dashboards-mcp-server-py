# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Tests for tool executor: JSONPath extraction, JSON Patch, diff preview, routing."""

import json
import pytest

from tools.tool_executor import _extract_jsonpath, _apply_json_patch, _diff_preview


class TestExtractJsonpath:
    """Tests for minimal JSONPath extraction."""

    def test_simple_key(self):
        obj = {'attributes': {'title': 'My Dashboard'}}
        assert _extract_jsonpath(obj, '$.attributes.title') == 'My Dashboard'

    def test_nested_key(self):
        obj = {'a': {'b': {'c': 42}}}
        assert _extract_jsonpath(obj, '$.a.b.c') == 42

    def test_array_index(self):
        obj = {'items': [{'name': 'first'}, {'name': 'second'}]}
        assert _extract_jsonpath(obj, '$.items[1].name') == 'second'

    def test_root_key(self):
        obj = {'id': 'abc123'}
        assert _extract_jsonpath(obj, '$.id') == 'abc123'

    def test_missing_key_raises(self):
        obj = {'a': 1}
        with pytest.raises(KeyError):
            _extract_jsonpath(obj, '$.b')

    def test_array_out_of_bounds_raises(self):
        obj = {'items': [1, 2]}
        with pytest.raises(IndexError):
            _extract_jsonpath(obj, '$.items[5]')

    def test_returns_dict(self):
        obj = {'attributes': {'panels': [{'id': 1}]}}
        result = _extract_jsonpath(obj, '$.attributes')
        assert isinstance(result, dict)
        assert 'panels' in result


class TestApplyJsonPatch:
    """Tests for RFC 6902 JSON Patch application."""

    def test_replace(self):
        obj = {'attributes': {'title': 'Old'}}
        patched = _apply_json_patch(obj, [
            {'op': 'replace', 'path': '/attributes/title', 'value': 'New'},
        ])
        assert patched['attributes']['title'] == 'New'
        # Original unchanged
        assert obj['attributes']['title'] == 'Old'

    def test_add(self):
        obj = {'attributes': {}}
        patched = _apply_json_patch(obj, [
            {'op': 'add', 'path': '/attributes/description', 'value': 'Added'},
        ])
        assert patched['attributes']['description'] == 'Added'

    def test_remove(self):
        obj = {'attributes': {'title': 'X', 'description': 'Y'}}
        patched = _apply_json_patch(obj, [
            {'op': 'remove', 'path': '/attributes/description'},
        ])
        assert 'description' not in patched['attributes']
        # Original unchanged
        assert 'description' in obj['attributes']

    def test_multiple_ops(self):
        obj = {'attributes': {'title': 'Old', 'version': 1}}
        patched = _apply_json_patch(obj, [
            {'op': 'replace', 'path': '/attributes/title', 'value': 'New'},
            {'op': 'replace', 'path': '/attributes/version', 'value': 2},
        ])
        assert patched['attributes']['title'] == 'New'
        assert patched['attributes']['version'] == 2

    def test_add_to_list(self):
        obj = {'tags': ['a', 'b']}
        patched = _apply_json_patch(obj, [
            {'op': 'add', 'path': '/tags/1', 'value': 'inserted'},
        ])
        assert patched['tags'] == ['a', 'inserted', 'b']

    def test_remove_from_list(self):
        obj = {'tags': ['a', 'b', 'c']}
        patched = _apply_json_patch(obj, [
            {'op': 'remove', 'path': '/tags/1'},
        ])
        assert patched['tags'] == ['a', 'c']


class TestDiffPreview:
    """Tests for diff preview generation."""

    def test_no_changes(self):
        obj = {'a': 1, 'b': 2}
        diffs = _diff_preview(obj, obj)
        assert diffs == []

    def test_value_change(self):
        original = {'attributes': {'title': 'Old'}}
        patched = {'attributes': {'title': 'New'}}
        diffs = _diff_preview(original, patched)
        assert len(diffs) == 1
        assert diffs[0]['from'] == 'Old'
        assert diffs[0]['to'] == 'New'

    def test_added_key(self):
        original = {'a': 1}
        patched = {'a': 1, 'b': 2}
        diffs = _diff_preview(original, patched)
        assert len(diffs) == 1
        assert diffs[0]['to'] == 2

    def test_removed_key(self):
        original = {'a': 1, 'b': 2}
        patched = {'a': 1}
        diffs = _diff_preview(original, patched)
        assert len(diffs) == 1
        assert diffs[0]['from'] == 2
        assert diffs[0]['to'] is None

    def test_nested_change(self):
        original = {'a': {'b': {'c': 1}}}
        patched = {'a': {'b': {'c': 2}}}
        diffs = _diff_preview(original, patched)
        assert len(diffs) == 1
        assert '/a/b/c' in diffs[0]['path']


class TestExecuteToolRouting:
    """Tests for tool executor routing logic (unit, no network)."""

    @pytest.mark.asyncio
    async def test_readonly_blocks_write(self):
        from tools.tool_executor import execute_tool

        tool_info = {
            'display_name': 'CreateSavedObjectTool',
            'method': 'POST',
            'path': '/api/saved_objects/{type}',
        }
        result = await execute_tool(
            client=None, tool_info=tool_info,
            arguments={'type': 'dashboard', 'attributes': {}},
            readonly=True,
        )
        parsed = json.loads(result)
        assert 'error' in parsed
        assert 'Readonly' in parsed['error']

    @pytest.mark.asyncio
    async def test_local_tool_link_discover(self):
        from unittest.mock import AsyncMock
        from tools.tool_executor import execute_tool

        mock_client = AsyncMock()
        mock_client.base_url = 'http://localhost:5601'

        tool_info = {
            'display_name': 'link_discover',
            'method': 'LOCAL',
            'path': '',
        }
        result = await execute_tool(
            client=mock_client, tool_info=tool_info,
            arguments={'dataviewId': 'logs-*', 'query': 'source=logs-*'},
        )
        parsed = json.loads(result)
        assert 'link' in parsed
        assert 'discover' in parsed['link']

    @pytest.mark.asyncio
    async def test_local_tool_link_dashboard(self):
        from unittest.mock import AsyncMock
        from tools.tool_executor import execute_tool

        mock_client = AsyncMock()
        mock_client.base_url = 'http://localhost:5601'

        tool_info = {
            'display_name': 'link_dashboard',
            'method': 'LOCAL',
            'path': '',
        }
        result = await execute_tool(
            client=mock_client, tool_info=tool_info,
            arguments={'uid': 'abc123'},
        )
        parsed = json.loads(result)
        assert 'link' in parsed
        assert 'abc123' in parsed['link']

    @pytest.mark.asyncio
    async def test_scope_denied(self):
        from tools.tool_executor import execute_tool
        from tools.scopes import ScopeChecker

        checker = ScopeChecker(scopes=['saved_objects:read:*'])
        tool_info = {
            'display_name': 'CreateSavedObjectTool',
            'method': 'POST',
            'path': '/api/saved_objects/{type}',
        }
        result = await execute_tool(
            client=None, tool_info=tool_info,
            arguments={'type': 'dashboard', 'attributes': {}},
            scope_checker=checker,
        )
        parsed = json.loads(result)
        assert 'Permission denied' in parsed['error']
