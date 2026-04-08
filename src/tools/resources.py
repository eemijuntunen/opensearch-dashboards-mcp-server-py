# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""MCP Resources — read-only, cacheable context for LLM token efficiency.

Aligned with OSD-MCP RFC Section 6.1.
"""

import json
import hashlib
import logging
import time
from typing import Any

from dashboards import DashboardsClient

logger = logging.getLogger(__name__)


async def workspace_summary(client: DashboardsClient, tenant: str = '') -> dict:
    """osd.workspace.summary://<tenant>

    Counts of dashboards/visualizations/saved searches/data views; top tags; last updated.
    """
    counts = {}
    for obj_type in ('dashboard', 'visualization', 'search', 'index-pattern'):
        try:
            resp = await client.get('/api/saved_objects/_find', params={
                'type': obj_type, 'per_page': 1,
            })
            counts[obj_type] = resp.get('total', 0)
        except Exception:
            counts[obj_type] = -1

    body = {
        'tenant': tenant or '(default)',
        'counts': counts,
        'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
    }
    return _with_metadata(body)


async def dashboard_summary(client: DashboardsClient, dashboard_id: str) -> dict:
    """osd.dashboard.summary://<id>

    Title, panel type counts, variables, time range, stable links — no full JSON.
    """
    raw = await client.get(f'/api/saved_objects/dashboard/{dashboard_id}')
    attrs = raw.get('attributes', {})

    panels = []
    panels_json = attrs.get('panelsJSON', '[]')
    try:
        panels = json.loads(panels_json) if isinstance(panels_json, str) else panels_json
    except (json.JSONDecodeError, TypeError):
        pass

    panel_types: dict[str, int] = {}
    for p in panels:
        t = p.get('type', p.get('embeddableConfig', {}).get('type', 'unknown'))
        panel_types[t] = panel_types.get(t, 0) + 1

    body = {
        'id': raw.get('id', dashboard_id),
        'title': attrs.get('title', ''),
        'description': attrs.get('description', ''),
        'panelCount': len(panels),
        'panelTypes': panel_types,
        'timeFrom': attrs.get('timeFrom', ''),
        'timeTo': attrs.get('timeTo', ''),
        'updatedAt': raw.get('updated_at', ''),
    }
    return _with_metadata(body)


async def dataview_fields(client: DashboardsClient, dataview_id: str) -> dict:
    """osd.dataview.fields://<dataviewId>

    Field list with type, searchable/aggregable flags.
    """
    raw = await client.get(f'/api/saved_objects/index-pattern/{dataview_id}')
    attrs = raw.get('attributes', {})

    fields_str = attrs.get('fields', '[]')
    try:
        fields = json.loads(fields_str) if isinstance(fields_str, str) else fields_str
    except (json.JSONDecodeError, TypeError):
        fields = []

    compact = [
        {
            'name': f.get('name', ''),
            'type': f.get('type', ''),
            'searchable': f.get('searchable', False),
            'aggregatable': f.get('aggregatable', False),
            'scripted': f.get('scripted', False),
        }
        for f in fields
    ]

    body = {
        'dataviewId': dataview_id,
        'title': attrs.get('title', ''),
        'fieldCount': len(compact),
        'fields': compact,
    }
    return _with_metadata(body)


async def index_sample(client: DashboardsClient, index: str, k: int = 50) -> dict:
    """osd.index.sample://<indexOrPattern>?k=<n>

    Sample docs for schema inference prior to PPL generation.
    """
    try:
        resp = await client.os_post(f'/{index}/_search', json={
            'size': min(k, 100),
            '_source': True,
            'query': {'match_all': {}},
        })
        hits = resp.get('hits', {}).get('hits', [])
        docs = [h.get('_source', {}) for h in hits]
    except Exception as e:
        docs = []
        logger.warning(f'index_sample failed for {index}: {e}')

    body = {
        'index': index,
        'sampleCount': len(docs),
        'docs': docs,
    }
    return _with_metadata(body)


def _with_metadata(body: dict) -> dict:
    """Add etag, size, expires metadata to a resource response."""
    raw = json.dumps(body, sort_keys=True, default=str)
    body['_meta'] = {
        'etag': hashlib.md5(raw.encode()).hexdigest()[:12],
        'size': len(raw),
        'expires': 300,  # 5 min cache hint
    }
    return body
