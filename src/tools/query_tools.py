# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""PPL, DQL, and field_caps query tools aligned with the OSD-MCP RFC."""

QUERY_TOOLS = {
    'run_ppl': {
        'display_name': 'run_ppl',
        'description': (
            'Execute a PPL query against OpenSearch. Returns columns, rows, stats, '
            'and a Discover deep link. Enforces time-range and row/byte caps.'
        ),
        'method': 'POST',
        'path': '/_plugins/_ppl',
        'backend': 'opensearch',
        'input_schema': {
            'type': 'object',
            'properties': {
                'query': {
                    'type': 'string',
                    'description': 'PPL query string (e.g. "source=logs-* | where status >= 500")',
                },
                'dataviewId': {
                    'type': 'string',
                    'description': 'Index pattern / data view to query',
                },
                'time': {
                    'type': 'object',
                    'description': 'Time range {"from": "now-24h", "to": "now"}',
                    'properties': {
                        'from': {'type': 'string'},
                        'to': {'type': 'string'},
                    },
                },
                'maxRows': {
                    'type': 'integer',
                    'description': 'Maximum rows to return (default 5000)',
                },
                'dryRun': {
                    'type': 'boolean',
                    'description': 'If true, validate and explain the query without executing',
                },
            },
            'required': ['query'],
        },
    },
    'explain_ppl': {
        'display_name': 'explain_ppl',
        'description': (
            'Validate and explain a PPL query. Returns a natural-language explanation '
            'and checks guardrails (time range, wildcards).'
        ),
        'method': 'POST',
        'path': '/_plugins/_ppl/_explain',
        'backend': 'opensearch',
        'input_schema': {
            'type': 'object',
            'properties': {
                'query': {
                    'type': 'string',
                    'description': 'PPL query to explain',
                },
            },
            'required': ['query'],
        },
    },
    'run_dql': {
        'display_name': 'run_dql',
        'description': (
            'Execute a DQL (Dashboards Query Language) search via the Dashboards search API.'
        ),
        'method': 'POST',
        'path': '/internal/search/opensearch',
        'input_schema': {
            'type': 'object',
            'properties': {
                'dataviewId': {
                    'type': 'string',
                    'description': 'Index pattern / data view ID',
                },
                'query': {
                    'type': 'string',
                    'description': 'DQL query string',
                },
                'time': {
                    'type': 'object',
                    'description': 'Time range {"from": "now-24h", "to": "now"}',
                    'properties': {
                        'from': {'type': 'string'},
                        'to': {'type': 'string'},
                    },
                },
                'maxRows': {
                    'type': 'integer',
                    'description': 'Maximum rows (default 500)',
                },
            },
            'required': ['dataviewId', 'query'],
        },
    },
    'field_caps': {
        'display_name': 'field_caps',
        'description': (
            'Get field capabilities (names, types, searchable/aggregable) for an index pattern. '
            'Useful for query planning before running PPL/DQL.'
        ),
        'method': 'GET',
        'path': '/{index}/_field_caps',
        'backend': 'opensearch',
        'input_schema': {
            'type': 'object',
            'properties': {
                'index': {
                    'type': 'string',
                    'description': 'Index pattern (e.g. "logs-*")',
                },
                'fields': {
                    'type': 'string',
                    'description': 'Comma-separated field names, or * for all',
                    'default': '*',
                },
            },
            'required': ['index'],
        },
    },
}
