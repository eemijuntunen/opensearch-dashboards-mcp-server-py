# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Tool-level scope checking for fine-grained permissions."""

import fnmatch
import logging
import os
from typing import Optional


logger = logging.getLogger(__name__)

# Scope patterns mapped to tool names
TOOL_SCOPES = {
    # Query tools
    'run_ppl': 'ppl:query:{dataviewId}',
    'explain_ppl': 'ppl:query:{dataviewId}',
    'run_dql': 'ppl:query:{dataviewId}',
    'field_caps': 'ppl:query:{dataviewId}',
    # Saved objects read
    'ListSavedObjectsTool': 'saved_objects:read:{type}',
    'GetSavedObjectTool': 'saved_objects:read:{type}',
    'BulkGetSavedObjectsTool': 'saved_objects:read:*',
    'ExportSavedObjectsTool': 'saved_objects:read:*',
    'search_saved_objects': 'saved_objects:read:*',
    'get_saved_object_property': 'saved_objects:read:{type}',
    # Saved objects write
    'CreateSavedObjectTool': 'saved_objects:write:{type}',
    'UpdateSavedObjectTool': 'saved_objects:write:{type}',
    'DeleteSavedObjectTool': 'saved_objects:write:{type}',
    'ImportSavedObjectsTool': 'saved_objects:write:*',
    'patch_saved_object': 'saved_objects:write:{type}',
    'create_or_update_dashboard': 'saved_objects:write:dashboard',
    'create_visualization_from_ppl': 'saved_objects:write:visualization',
    # Observability
    'trace_find': 'observability:read',
    'alerts_list': 'observability:read',
    'alerts_ack': 'observability:write',
    'add_annotation': 'observability:write',
    # Links
    'link_discover': 'links:generate',
    'link_dashboard': 'links:generate',
    # Health (always allowed)
    'DashboardsHealthTool': '*',
}


class ScopeChecker:
    """Checks if a tool call is allowed by the configured scopes."""

    def __init__(self, scopes: Optional[list[str]] = None):
        if scopes is not None:
            self.scopes = scopes
        else:
            env = os.getenv('OSD_SCOPES', '')
            self.scopes = [s.strip() for s in env.split(',') if s.strip()] if env else ['*']

    def check(self, tool_name: str, arguments: dict = None) -> bool:
        """Check if the tool call is allowed.

        Returns True if allowed, False if denied.
        """
        if '*' in self.scopes:
            return True

        required = TOOL_SCOPES.get(tool_name)
        if not required:
            return True  # Unknown tools are allowed by default

        # Wildcard scope in TOOL_SCOPES means always allowed
        if required == '*':
            return True

        # Resolve placeholders from arguments
        args = arguments or {}
        resolved = required.format_map({
            'type': args.get('type', '*'),
            'dataviewId': args.get('dataviewId', args.get('index', '*')),
        })

        # Check if any configured scope matches
        for scope in self.scopes:
            if fnmatch.fnmatch(resolved, scope):
                return True

        logger.warning(f'Scope denied: tool={tool_name} required={resolved} have={self.scopes}')
        return False
