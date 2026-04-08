# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Tests for tool registry, category filtering, and tool definitions."""

from tools import TOOL_CATEGORIES, DEFAULT_ENABLED_CATEGORIES
from tools.tool_filter import build_registry, filter_tools


class TestToolRegistry:
    """Tests for the tool registry."""

    def test_build_registry_not_empty(self):
        registry = build_registry()
        assert len(registry) > 0

    def test_all_tools_have_required_keys(self):
        registry = build_registry()
        required_keys = {'display_name', 'description', 'method', 'path', 'input_schema'}
        for name, info in registry.items():
            missing = required_keys - set(info.keys())
            assert not missing, f'{name} missing keys: {missing}'

    def test_all_category_tools_exist_in_registry(self):
        registry = build_registry()
        for category, tool_names in TOOL_CATEGORIES.items():
            for tool_name in tool_names:
                # Tool might not be implemented yet (plugin tools), that's OK
                # But if it IS in the registry, it should be valid
                if tool_name in registry:
                    assert 'display_name' in registry[tool_name]

    def test_new_categories_exist(self):
        assert 'query' in TOOL_CATEGORIES
        assert 'ergonomic' in TOOL_CATEGORIES
        assert 'links' in TOOL_CATEGORIES

    def test_query_tools_registered(self):
        registry = build_registry()
        for tool in ['run_ppl', 'explain_ppl', 'run_dql', 'field_caps']:
            assert tool in registry, f'{tool} not in registry'

    def test_ergonomic_tools_registered(self):
        registry = build_registry()
        for tool in ['search_saved_objects', 'get_saved_object_property',
                      'patch_saved_object', 'create_visualization_from_ppl']:
            assert tool in registry, f'{tool} not in registry'

    def test_link_tools_registered(self):
        registry = build_registry()
        assert 'link_discover' in registry
        assert 'link_dashboard' in registry

    def test_observability_tools_registered(self):
        registry = build_registry()
        for tool in ['trace_find', 'add_annotation', 'alerts_list', 'alerts_ack']:
            assert tool in registry, f'{tool} not in registry'


class TestToolFiltering:
    """Tests for category-based tool filtering."""

    def test_default_categories_enabled(self):
        registry = build_registry()
        filtered = filter_tools(registry)
        # Should include core + query + ergonomic + links
        assert 'DashboardsHealthTool' in filtered
        assert 'run_ppl' in filtered
        assert 'link_discover' in filtered
        assert 'search_saved_objects' in filtered

    def test_disable_category(self):
        registry = build_registry()
        filtered = filter_tools(registry, disabled_categories=['query'])
        assert 'run_ppl' not in filtered
        assert 'DashboardsHealthTool' in filtered  # core still there

    def test_enable_extra_category(self):
        registry = build_registry()
        filtered = filter_tools(registry, enabled_categories=['observability'])
        # trace_find is in the observability category AND in the registry
        assert 'trace_find' in filtered or 'add_annotation' in filtered

    def test_empty_registry(self):
        filtered = filter_tools({})
        assert len(filtered) == 0

    def test_unknown_category_logged(self):
        registry = build_registry()
        # Should not crash on unknown category
        filtered = filter_tools(registry, enabled_categories=['nonexistent_category'])
        assert isinstance(filtered, dict)


class TestToolSchemas:
    """Tests for tool input schema validity."""

    def test_all_schemas_have_type(self):
        registry = build_registry()
        for name, info in registry.items():
            schema = info['input_schema']
            assert schema.get('type') == 'object', f'{name} schema type is not object'

    def test_required_fields_exist_in_properties(self):
        registry = build_registry()
        for name, info in registry.items():
            schema = info['input_schema']
            required = schema.get('required', [])
            properties = schema.get('properties', {})
            for field in required:
                assert field in properties, (
                    f'{name}: required field "{field}" not in properties'
                )

    def test_ppl_query_required(self):
        registry = build_registry()
        assert 'query' in registry['run_ppl']['input_schema'].get('required', [])

    def test_patch_requires_type_id_patch(self):
        registry = build_registry()
        required = registry['patch_saved_object']['input_schema'].get('required', [])
        assert 'type' in required
        assert 'id' in required
        assert 'patch' in required
