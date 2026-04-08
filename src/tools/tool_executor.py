# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Executes MCP tool calls against the OpenSearch Dashboards API.

Handles Dashboards API tools, direct OpenSearch tools (PPL/DQL/field_caps),
local tools (deep links), and ergonomic tools (JSONPath, JSON Patch preview).
"""

import copy
import json
import logging
import time
from typing import Any

from dashboards import DashboardsClient
from tools.audit import AuditLogger
from tools.guardrails import GuardrailConfig, validate_ppl_query, enforce_row_cap, enforce_byte_cap
from tools.link_tools import generate_discover_link, generate_dashboard_link
from tools.scopes import ScopeChecker


logger = logging.getLogger(__name__)


def _extract_jsonpath(obj: Any, path: str) -> Any:
    """Minimal JSONPath: supports $.key.subkey and $.key[0] notation."""
    parts = path.lstrip('$').lstrip('.').split('.')
    current = obj
    for part in parts:
        if not part:
            continue
        # Handle array index: key[0]
        if '[' in part:
            key, idx = part.rstrip(']').split('[')
            current = current[key][int(idx)]
        else:
            current = current[part]
    return current


def _apply_json_patch(obj: dict, patch: list[dict]) -> dict:
    """Apply RFC 6902 JSON Patch operations (add, remove, replace)."""
    result = copy.deepcopy(obj)
    for op in patch:
        operation = op['op']
        path_parts = op['path'].strip('/').split('/')
        # Navigate to parent
        target = result
        for part in path_parts[:-1]:
            target = target[int(part)] if part.isdigit() else target[part]
        key = path_parts[-1]
        key = int(key) if isinstance(target, list) and key.isdigit() else key

        if operation == 'replace':
            target[key] = op['value']
        elif operation == 'add':
            if isinstance(target, list):
                target.insert(int(key), op['value'])
            else:
                target[key] = op['value']
        elif operation == 'remove':
            if isinstance(target, list):
                del target[int(key)]
            else:
                del target[key]
    return result


def _diff_preview(original: dict, patched: dict) -> list[dict]:
    """Generate a simple diff between original and patched objects."""
    diffs = []

    def _compare(path: str, a: Any, b: Any):
        if type(a) != type(b):
            diffs.append({'path': path, 'from': a, 'to': b})
        elif isinstance(a, dict):
            for k in set(list(a.keys()) + list(b.keys())):
                _compare(f'{path}/{k}', a.get(k), b.get(k))
        elif isinstance(a, list):
            if a != b:
                diffs.append({'path': path, 'from': a, 'to': b})
        elif a != b:
            diffs.append({'path': path, 'from': a, 'to': b})

    _compare('', original, patched)
    return diffs


async def execute_tool(
    client: DashboardsClient,
    tool_info: dict,
    arguments: dict[str, Any],
    audit: AuditLogger | None = None,
    scope_checker: ScopeChecker | None = None,
    readonly: bool = False,
    guardrail_config: GuardrailConfig | None = None,
) -> str:
    """Execute a tool by making the corresponding API call."""
    tool_name = tool_info['display_name']
    method = tool_info['method']
    path = tool_info['path']
    backend = tool_info.get('backend', 'dashboards')
    action = 'read' if method in ('GET', 'LOCAL') else 'write'
    gc = guardrail_config or GuardrailConfig()

    # Readonly check
    if readonly and method not in ('GET', 'LOCAL'):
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

    try:
        # --- Local tools (deep links) ---
        if method == 'LOCAL':
            base_url = client.base_url
            if tool_name == 'link_discover':
                result = {'link': generate_discover_link(base_url, arguments)}
            elif tool_name == 'link_dashboard':
                result = {'link': generate_dashboard_link(base_url, arguments)}
            else:
                result = {'error': f'Unknown local tool: {tool_name}'}
            return json.dumps(result, indent=2)

        # --- PPL with guardrails ---
        if tool_name == 'run_ppl':
            return await _execute_ppl(client, arguments, gc, audit)

        # --- JSONPath property fetch ---
        if tool_name == 'get_saved_object_property':
            return await _execute_jsonpath_get(client, arguments)

        # --- JSON Patch with preview ---
        if tool_name == 'patch_saved_object':
            return await _execute_patch(client, arguments, readonly, audit)

        # --- Standard API call ---
        # Substitute path parameters
        path_params = {}
        for key, value in list(arguments.items()):
            placeholder = '{' + key + '}'
            if placeholder in path:
                path = path.replace(placeholder, str(value))
                path_params[key] = value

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

        # Route to OpenSearch or Dashboards
        if backend == 'opensearch':
            result = await client.os_request(method, path, **kwargs)
        else:
            result = await client.request(method, path, **kwargs)

        duration_ms = (time.monotonic() - start) * 1000
        result_str = result if isinstance(result, str) else json.dumps(result, indent=2, default=str)
        result_str = enforce_byte_cap(result_str, gc.max_bytes)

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


async def _execute_ppl(
    client: DashboardsClient, arguments: dict, gc: GuardrailConfig,
    audit: AuditLogger | None,
) -> str:
    """Execute PPL with guardrails: validation, time defaults, row/byte caps, dry-run."""
    query = arguments['query']
    time_range = arguments.get('time', {})
    max_rows = arguments.get('maxRows', gc.max_rows)
    dry_run = arguments.get('dryRun', False)

    warnings = validate_ppl_query(query, time_range, gc)

    # Dry-run: just validate and return warnings + explain
    if dry_run:
        try:
            explain = await client.os_post('/_plugins/_ppl/_explain', json={'query': query})
        except Exception as e:
            explain = {'error': str(e)}
        return json.dumps({'dryRun': True, 'warnings': warnings, 'explain': explain}, indent=2)

    # Execute
    body: dict[str, Any] = {'query': query}
    if max_rows:
        body['fetch_size'] = min(max_rows, gc.max_rows)

    result = await client.os_post('/_plugins/_ppl', json=body)
    if isinstance(result, dict):
        result = enforce_row_cap(result, max_rows)
        if warnings:
            result.setdefault('warnings', []).extend(warnings)

    result_str = json.dumps(result, indent=2, default=str)
    return enforce_byte_cap(result_str, gc.max_bytes)


async def _execute_jsonpath_get(client: DashboardsClient, arguments: dict) -> str:
    """Fetch a single property from a saved object via JSONPath."""
    obj_type = arguments['type']
    obj_id = arguments['id']
    jsonpath = arguments['jsonpath']

    raw = await client.get(f'/api/saved_objects/{obj_type}/{obj_id}')
    try:
        value = _extract_jsonpath(raw, jsonpath)
    except (KeyError, IndexError, TypeError) as e:
        return json.dumps({'error': f'JSONPath "{jsonpath}" not found: {e}'})

    return json.dumps({'jsonpath': jsonpath, 'value': value}, indent=2, default=str)


async def _execute_patch(
    client: DashboardsClient, arguments: dict, readonly: bool,
    audit: AuditLogger | None,
) -> str:
    """Apply JSON Patch with optional preview mode."""
    obj_type = arguments['type']
    obj_id = arguments['id']
    patch_ops = arguments['patch']
    preview = arguments.get('preview', False)

    # Fetch current object
    raw = await client.get(f'/api/saved_objects/{obj_type}/{obj_id}')
    patched = _apply_json_patch(raw, patch_ops)

    if preview:
        diffs = _diff_preview(raw, patched)
        return json.dumps({'preview': True, 'diffs': diffs, 'ok': len(diffs) > 0}, indent=2, default=str)

    if readonly:
        return json.dumps({'error': 'Readonly mode: set --enable-write and preview=false to apply.'})

    # Apply: PUT the patched attributes back
    attrs = patched.get('attributes', {})
    result = await client.put(f'/api/saved_objects/{obj_type}/{obj_id}', json={'attributes': attrs})

    if audit:
        audit.log_tool_call(
            tool='patch_saved_object',
            target={'type': obj_type, 'id': obj_id},
            action='write',
        )

    return json.dumps(result, indent=2, default=str)
