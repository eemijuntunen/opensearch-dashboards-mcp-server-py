# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Observability tools: trace search, annotations, alert ack — aligned with OSD-MCP RFC."""

OBSERVABILITY_TOOLS = {
    'trace_find': {
        'display_name': 'trace_find',
        'description': (
            'Search traces by service name, duration, and error status. '
            'Uses the Trace Analytics indices.'
        ),
        'method': 'GET',
        'path': '/api/observability/trace_analytics/traces',
        'input_schema': {
            'type': 'object',
            'properties': {
                'service': {
                    'type': 'string',
                    'description': 'Service name to filter traces',
                },
                'minDurationMs': {
                    'type': 'integer',
                    'description': 'Minimum trace duration in milliseconds',
                },
                'errorOnly': {
                    'type': 'boolean',
                    'description': 'Only return traces with errors',
                },
                'time': {
                    'type': 'object',
                    'description': 'Time range {"from": "now-6h", "to": "now"}',
                    'properties': {
                        'from': {'type': 'string'},
                        'to': {'type': 'string'},
                    },
                },
                'maxTraces': {
                    'type': 'integer',
                    'description': 'Maximum traces to return (default 200)',
                },
            },
        },
    },
    'add_annotation': {
        'display_name': 'add_annotation',
        'description': (
            'Add a time-based annotation (e.g. deployment marker, incident start). '
            'Annotations appear on dashboards and Discover timelines.'
        ),
        'method': 'POST',
        'path': '/api/observability/operational_panels/annotations',
        'input_schema': {
            'type': 'object',
            'properties': {
                'time': {
                    'type': 'string',
                    'description': 'ISO 8601 timestamp for the annotation',
                },
                'text': {
                    'type': 'string',
                    'description': 'Annotation text (e.g. "Rollback v2025.09.12")',
                },
                'tags': {
                    'type': 'array',
                    'items': {'type': 'string'},
                    'description': 'Tags for categorization (e.g. ["deploy", "rollback"])',
                },
            },
            'required': ['time', 'text'],
        },
    },
    'alerts_list': {
        'display_name': 'alerts_list',
        'description': 'List active alerts from the Alerting plugin.',
        'method': 'GET',
        'path': '/api/alerting/alerts',
        'input_schema': {
            'type': 'object',
            'properties': {
                'severityLevel': {
                    'type': 'string',
                    'description': 'Filter by severity (1-5)',
                },
                'alertState': {
                    'type': 'string',
                    'description': 'Filter by state: ACTIVE, ACKNOWLEDGED, COMPLETED, ERROR',
                },
                'size': {
                    'type': 'integer',
                    'description': 'Max alerts to return (default 20)',
                },
            },
        },
    },
    'alerts_ack': {
        'display_name': 'alerts_ack',
        'description': 'Acknowledge one or more active alerts.',
        'method': 'POST',
        'path': '/api/alerting/alerts/{monitorId}/_acknowledge',
        'input_schema': {
            'type': 'object',
            'properties': {
                'monitorId': {
                    'type': 'string',
                    'description': 'Monitor ID that owns the alerts',
                },
                'alertIds': {
                    'type': 'array',
                    'items': {'type': 'string'},
                    'description': 'Alert IDs to acknowledge',
                },
            },
            'required': ['monitorId', 'alertIds'],
        },
    },
}
