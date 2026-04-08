# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Tests for MCP resources: workspace summary, dashboard summary, dataview fields, index sample."""

import json
import pytest
from unittest.mock import AsyncMock, MagicMock

from tools.resources import (
    workspace_summary,
    dashboard_summary,
    dataview_fields,
    index_sample,
    _with_metadata,
)


def _mock_client():
    client = AsyncMock()
    return client


class TestWorkspaceSummary:
    """Tests for workspace summary resource."""

    @pytest.mark.asyncio
    async def test_returns_counts(self):
        client = _mock_client()
        client.get.return_value = {'total': 5}

        result = await workspace_summary(client, 'test-tenant')
        assert result['tenant'] == 'test-tenant'
        assert 'counts' in result
        assert 'dashboard' in result['counts']
        assert result['counts']['dashboard'] == 5

    @pytest.mark.asyncio
    async def test_default_tenant(self):
        client = _mock_client()
        client.get.return_value = {'total': 0}

        result = await workspace_summary(client)
        assert result['tenant'] == '(default)'

    @pytest.mark.asyncio
    async def test_has_metadata(self):
        client = _mock_client()
        client.get.return_value = {'total': 0}

        result = await workspace_summary(client)
        assert '_meta' in result
        assert 'etag' in result['_meta']
        assert 'size' in result['_meta']
        assert 'expires' in result['_meta']

    @pytest.mark.asyncio
    async def test_api_error_returns_negative(self):
        client = _mock_client()
        client.get.side_effect = Exception('connection refused')

        result = await workspace_summary(client)
        # Should return -1 for failed counts, not crash
        assert result['counts']['dashboard'] == -1


class TestDashboardSummary:
    """Tests for dashboard summary resource."""

    @pytest.mark.asyncio
    async def test_extracts_title_and_panels(self):
        client = _mock_client()
        client.get.return_value = {
            'id': 'dash-1',
            'attributes': {
                'title': 'Prod Errors',
                'description': 'Error dashboard',
                'panelsJSON': json.dumps([
                    {'type': 'visualization'},
                    {'type': 'visualization'},
                    {'type': 'search'},
                ]),
            },
            'updated_at': '2025-01-01T00:00:00Z',
        }

        result = await dashboard_summary(client, 'dash-1')
        assert result['title'] == 'Prod Errors'
        assert result['panelCount'] == 3
        assert result['panelTypes']['visualization'] == 2
        assert result['panelTypes']['search'] == 1

    @pytest.mark.asyncio
    async def test_empty_panels(self):
        client = _mock_client()
        client.get.return_value = {
            'id': 'dash-2',
            'attributes': {'title': 'Empty', 'panelsJSON': '[]'},
        }

        result = await dashboard_summary(client, 'dash-2')
        assert result['panelCount'] == 0

    @pytest.mark.asyncio
    async def test_invalid_panels_json(self):
        client = _mock_client()
        client.get.return_value = {
            'id': 'dash-3',
            'attributes': {'title': 'Bad', 'panelsJSON': 'not-json'},
        }

        result = await dashboard_summary(client, 'dash-3')
        assert result['panelCount'] == 0


class TestDataviewFields:
    """Tests for dataview fields resource."""

    @pytest.mark.asyncio
    async def test_extracts_fields(self):
        client = _mock_client()
        client.get.return_value = {
            'attributes': {
                'title': 'logs-*',
                'fields': json.dumps([
                    {'name': '@timestamp', 'type': 'date', 'searchable': True,
                     'aggregatable': True, 'scripted': False},
                    {'name': 'status', 'type': 'integer', 'searchable': True,
                     'aggregatable': True, 'scripted': False},
                ]),
            },
        }

        result = await dataview_fields(client, 'logs-*')
        assert result['fieldCount'] == 2
        assert result['fields'][0]['name'] == '@timestamp'
        assert result['fields'][1]['type'] == 'integer'

    @pytest.mark.asyncio
    async def test_empty_fields(self):
        client = _mock_client()
        client.get.return_value = {'attributes': {'title': 'empty', 'fields': '[]'}}

        result = await dataview_fields(client, 'empty')
        assert result['fieldCount'] == 0


class TestIndexSample:
    """Tests for index sample resource."""

    @pytest.mark.asyncio
    async def test_returns_sample_docs(self):
        client = _mock_client()
        client.os_post.return_value = {
            'hits': {
                'hits': [
                    {'_source': {'status': 200, 'service': 'api'}},
                    {'_source': {'status': 500, 'service': 'web'}},
                ],
            },
        }

        result = await index_sample(client, 'logs-*', k=2)
        assert result['sampleCount'] == 2
        assert result['docs'][0]['status'] == 200

    @pytest.mark.asyncio
    async def test_api_error_returns_empty(self):
        client = _mock_client()
        client.os_post.side_effect = Exception('timeout')

        result = await index_sample(client, 'logs-*')
        assert result['sampleCount'] == 0
        assert result['docs'] == []


class TestWithMetadata:
    """Tests for resource metadata helper."""

    def test_adds_etag(self):
        result = _with_metadata({'key': 'value'})
        assert '_meta' in result
        assert len(result['_meta']['etag']) == 12

    def test_deterministic_etag(self):
        a = _with_metadata({'key': 'value'})
        b = _with_metadata({'key': 'value'})
        assert a['_meta']['etag'] == b['_meta']['etag']

    def test_different_content_different_etag(self):
        a = _with_metadata({'key': 'a'})
        b = _with_metadata({'key': 'b'})
        assert a['_meta']['etag'] != b['_meta']['etag']
