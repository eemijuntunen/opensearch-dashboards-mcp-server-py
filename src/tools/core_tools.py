# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Core tools for OpenSearch Dashboards MCP Server."""

from typing import Any, Optional


CORE_TOOLS = {
    'DashboardsHealthTool': {
        'display_name': 'DashboardsHealthTool',
        'description': 'Check OpenSearch Dashboards server health, status, and installed plugins.',
        'method': 'GET',
        'path': '/api/status',
        'input_schema': {
            'type': 'object',
            'properties': {},
        },
    },
    'ListSavedObjectsTool': {
        'display_name': 'ListSavedObjectsTool',
        'description': 'List or search saved objects by type (dashboard, visualization, index-pattern, search, etc.).',
        'method': 'GET',
        'path': '/api/saved_objects/_find',
        'input_schema': {
            'type': 'object',
            'properties': {
                'type': {
                    'type': 'string',
                    'description': 'Saved object type to filter by (e.g. dashboard, visualization, index-pattern)',
                },
                'search': {
                    'type': 'string',
                    'description': 'Search query to filter saved objects',
                },
                'per_page': {
                    'type': 'integer',
                    'description': 'Number of results per page (default 20)',
                },
                'page': {
                    'type': 'integer',
                    'description': 'Page number (default 1)',
                },
            },
        },
    },
    'GetSavedObjectTool': {
        'display_name': 'GetSavedObjectTool',
        'description': 'Get a specific saved object by type and ID.',
        'method': 'GET',
        'path': '/api/saved_objects/{type}/{id}',
        'input_schema': {
            'type': 'object',
            'properties': {
                'type': {'type': 'string', 'description': 'Saved object type'},
                'id': {'type': 'string', 'description': 'Saved object ID'},
            },
            'required': ['type', 'id'],
        },
    },
    'CreateSavedObjectTool': {
        'display_name': 'CreateSavedObjectTool',
        'description': 'Create a new saved object.',
        'method': 'POST',
        'path': '/api/saved_objects/{type}',
        'input_schema': {
            'type': 'object',
            'properties': {
                'type': {'type': 'string', 'description': 'Saved object type'},
                'attributes': {'type': 'object', 'description': 'Object attributes'},
                'references': {
                    'type': 'array',
                    'description': 'References to other saved objects',
                    'items': {'type': 'object'},
                },
            },
            'required': ['type', 'attributes'],
        },
    },
    'UpdateSavedObjectTool': {
        'display_name': 'UpdateSavedObjectTool',
        'description': 'Update an existing saved object.',
        'method': 'PUT',
        'path': '/api/saved_objects/{type}/{id}',
        'input_schema': {
            'type': 'object',
            'properties': {
                'type': {'type': 'string', 'description': 'Saved object type'},
                'id': {'type': 'string', 'description': 'Saved object ID'},
                'attributes': {'type': 'object', 'description': 'Updated attributes'},
            },
            'required': ['type', 'id', 'attributes'],
        },
    },
    'DeleteSavedObjectTool': {
        'display_name': 'DeleteSavedObjectTool',
        'description': 'Delete a saved object by type and ID.',
        'method': 'DELETE',
        'path': '/api/saved_objects/{type}/{id}',
        'input_schema': {
            'type': 'object',
            'properties': {
                'type': {'type': 'string', 'description': 'Saved object type'},
                'id': {'type': 'string', 'description': 'Saved object ID'},
            },
            'required': ['type', 'id'],
        },
    },
    'BulkGetSavedObjectsTool': {
        'display_name': 'BulkGetSavedObjectsTool',
        'description': 'Bulk retrieve multiple saved objects by type and ID.',
        'method': 'POST',
        'path': '/api/saved_objects/_bulk_get',
        'body_key': 'objects',
        'input_schema': {
            'type': 'object',
            'properties': {
                'objects': {
                    'type': 'array',
                    'description': 'Array of {type, id} objects to retrieve',
                    'items': {
                        'type': 'object',
                        'properties': {
                            'type': {'type': 'string'},
                            'id': {'type': 'string'},
                        },
                        'required': ['type', 'id'],
                    },
                },
            },
            'required': ['objects'],
        },
    },
    'ExportSavedObjectsTool': {
        'display_name': 'ExportSavedObjectsTool',
        'description': 'Export saved objects as NDJSON. Specify types or specific objects.',
        'method': 'POST',
        'path': '/api/saved_objects/_export',
        'input_schema': {
            'type': 'object',
            'properties': {
                'type': {
                    'type': 'array',
                    'items': {'type': 'string'},
                    'description': 'Types to export (e.g. ["dashboard", "visualization"])',
                },
                'objects': {
                    'type': 'array',
                    'items': {'type': 'object'},
                    'description': 'Specific objects to export [{type, id}]',
                },
                'includeReferencesDeep': {
                    'type': 'boolean',
                    'description': 'Include all referenced objects (default false)',
                },
            },
        },
    },
    'ImportSavedObjectsTool': {
        'display_name': 'ImportSavedObjectsTool',
        'description': 'Import saved objects from NDJSON data.',
        'method': 'POST',
        'path': '/api/saved_objects/_import',
        'input_schema': {
            'type': 'object',
            'properties': {
                'ndjson': {
                    'type': 'string',
                    'description': 'NDJSON string of saved objects to import',
                },
                'overwrite': {
                    'type': 'boolean',
                    'description': 'Overwrite existing objects (default false)',
                },
            },
            'required': ['ndjson'],
        },
    },
}
