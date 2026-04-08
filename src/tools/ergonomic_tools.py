# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""LLM-ergonomic saved object tools: search, JSONPath property fetch, JSON Patch with preview."""

ERGONOMIC_TOOLS = {
    'search_saved_objects': {
        'display_name': 'search_saved_objects',
        'description': (
            'Search saved objects across types with a text query. Returns compact summaries '
            '(id, type, title, updatedAt) — not full JSON.'
        ),
        'method': 'GET',
        'path': '/api/saved_objects/_find',
        'input_schema': {
            'type': 'object',
            'properties': {
                'type': {
                    'type': 'array',
                    'items': {'type': 'string'},
                    'description': 'Types to search (e.g. ["dashboard","visualization","search","index-pattern"])',
                },
                'q': {
                    'type': 'string',
                    'description': 'Text search query',
                },
                'per_page': {
                    'type': 'integer',
                    'description': 'Results per page (default 20)',
                },
            },
        },
    },
    'get_saved_object_property': {
        'display_name': 'get_saved_object_property',
        'description': (
            'Fetch a single property from a saved object using a JSONPath expression. '
            'Token-efficient alternative to fetching the full object. '
            'Example jsonpath: "$.attributes.title" or "$.attributes.panelsJSON".'
        ),
        'method': 'GET',
        'path': '/api/saved_objects/{type}/{id}',
        'input_schema': {
            'type': 'object',
            'properties': {
                'type': {'type': 'string', 'description': 'Saved object type'},
                'id': {'type': 'string', 'description': 'Saved object ID'},
                'jsonpath': {
                    'type': 'string',
                    'description': 'JSONPath expression (e.g. "$.attributes.title")',
                },
            },
            'required': ['type', 'id', 'jsonpath'],
        },
    },
    'patch_saved_object': {
        'display_name': 'patch_saved_object',
        'description': (
            'Apply a JSON Patch (RFC 6902) to a saved object. '
            'Set preview=true to see a diff without applying changes. '
            'Example patch: [{"op":"replace","path":"/attributes/title","value":"New Title"}]'
        ),
        'method': 'PUT',
        'path': '/api/saved_objects/{type}/{id}',
        'input_schema': {
            'type': 'object',
            'properties': {
                'type': {'type': 'string', 'description': 'Saved object type'},
                'id': {'type': 'string', 'description': 'Saved object ID'},
                'patch': {
                    'type': 'array',
                    'description': 'JSON Patch operations (RFC 6902)',
                    'items': {
                        'type': 'object',
                        'properties': {
                            'op': {'type': 'string', 'enum': ['add', 'remove', 'replace', 'move', 'copy', 'test']},
                            'path': {'type': 'string'},
                            'value': {},
                        },
                        'required': ['op', 'path'],
                    },
                },
                'preview': {
                    'type': 'boolean',
                    'description': 'If true, return a diff preview without applying (default false)',
                },
            },
            'required': ['type', 'id', 'patch'],
        },
    },
    'create_visualization_from_ppl': {
        'display_name': 'create_visualization_from_ppl',
        'description': (
            'Create a minimal saved visualization from PPL query output. '
            'Infers chart type (table, line, bar, area) from the result columns.'
        ),
        'method': 'POST',
        'path': '/api/saved_objects/visualization',
        'input_schema': {
            'type': 'object',
            'properties': {
                'title': {
                    'type': 'string',
                    'description': 'Visualization title',
                },
                'query': {
                    'type': 'string',
                    'description': 'PPL query that produces the data',
                },
                'chartType': {
                    'type': 'string',
                    'description': 'Chart type: table, line, bar, area (default: table)',
                    'enum': ['table', 'line', 'bar', 'area'],
                },
                'dataviewId': {
                    'type': 'string',
                    'description': 'Index pattern / data view ID',
                },
            },
            'required': ['title', 'query'],
        },
    },
}
