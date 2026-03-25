# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Executes MCP tool calls against the OpenSearch Dashboards API."""

import json
import logging
import time
from typing import Any

from dashboards import DashboardsClient
from tools.audit import AuditLogger
from tools.scopes import ScopeChecker


logger = logging.getLogger(__name__)


async def execute_tool(
    client: DashboardsClient,
    tool_info: dict,
    arguments: dict[str, Any],
    audit: AuditLogger | None = None,
    scope_checker: ScopeChecker | None = None,
    readonly: bool = False,
) -> str:
    """Execute a tool by making the corresponding Dashboards API call."""
    tool_name = tool_info['display_name']
    method = tool_info['method']
    path = tool_info['path']
    action = 'read' if method == 'GET' else 'write'

    # Readonly check — block all non-GET requests
    if readonly and method != 'GET':
        error_msg = f'Readonly mode: write operation {tool_name} is blocked. Set --enable-write to allow.'
        if audit:
            audit.log_tool_call(tool=tool_name, action=action, result='denied', error=error_msg)
        return json.dumps({'error': error_msg})

    # Scope check
    if scope_checker and not scope_checker.check(tool_name, arguments):
        error_msg = f'Permission denied: insufficient scope for {tool_name}'
        if audit:
            audit.log_tool_call(tool=tool_name, action=action, result='denied', error=error_msg)
        return json.dumps({'error': error_msg})

    start = time.monotonic()

    # Substitute path parameters from arguments
    path_params = {}
    for key, value in list(arguments.items()):
        placeholder = '{' + key + '}'
        if placeholder in path:
            path = path.replace(placeholder, str(value))
            path_params[key] = value

    # Remaining arguments become query params (GET) or body (POST/PUT)
    remaining = {k: v for k, v in arguments.items() if k not in path_params}

    kwargs: dict[str, Any] = {}
    if method == 'GET':
        kwargs['params'] = remaining if remaining else None
    elif method in ('POST', 'PUT'):
        body_key = tool_info.get('body_key')
        if body_key and body_key in remaining:
            kwargs['json'] = remaining[body_key]
        else:
            kwargs['json'] = remaining if remaining else None

    try:
        result = await client.request(method, path, **kwargs)
        duration_ms = (time.monotonic() - start) * 1000
        result_str = result if isinstance(result, str) else json.dumps(result, indent=2, default=str)

        if audit:
            audit.log_tool_call(
                tool=tool_name,
                target={'type': arguments.get('type', ''), 'id': arguments.get('id', '')},
                action=action,
                duration_ms=duration_ms,
                bytes_returned=len(result_str),
            )
        return result_str

    except Exception as e:
        duration_ms = (time.monotonic() - start) * 1000
        if audit:
            audit.log_tool_call(
                tool=tool_name, action=action, result='error',
                duration_ms=duration_ms, error=str(e),
            )
        raise
