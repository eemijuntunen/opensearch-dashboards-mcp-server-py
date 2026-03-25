# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Entry point for MCP Inspector (mcp dev) — Phase 1: Core CRUD tools."""

import json
import logging
from typing import Optional

from mcp.server.fastmcp import FastMCP

from dashboards import DashboardsClient, DashboardsConfig
from tools.tool_filter import build_registry, filter_tools
from tools.tool_executor import execute_tool

logging.basicConfig(level=logging.INFO)

config = DashboardsConfig.from_env()
client = DashboardsClient(config)
registry = build_registry()
tools = filter_tools(registry)

mcp = FastMCP('opensearch-dashboards-mcp-server')


@mcp.tool(description='Check OpenSearch Dashboards server health, status, and installed plugins.')
async def DashboardsHealthTool() -> str:
    return await execute_tool(client, tools['DashboardsHealthTool'], {})


@mcp.tool(description='List or search saved objects by type.')
async def ListSavedObjectsTool(type: str, search: Optional[str] = None, per_page: Optional[int] = None, page: Optional[int] = None) -> str:
    args = {'type': type}
    if search: args['search'] = search
    if per_page: args['per_page'] = per_page
    if page: args['page'] = page
    return await execute_tool(client, tools['ListSavedObjectsTool'], args)


@mcp.tool(description='Get a specific saved object by type and ID.')
async def GetSavedObjectTool(type: str, id: str) -> str:
    return await execute_tool(client, tools['GetSavedObjectTool'], {'type': type, 'id': id})


@mcp.tool(description='Create a new saved object.')
async def CreateSavedObjectTool(type: str, attributes: str, references: Optional[str] = None) -> str:
    args = {'type': type, 'attributes': json.loads(attributes)}
    if references: args['references'] = json.loads(references)
    return await execute_tool(client, tools['CreateSavedObjectTool'], args)


@mcp.tool(description='Update an existing saved object.')
async def UpdateSavedObjectTool(type: str, id: str, attributes: str) -> str:
    return await execute_tool(client, tools['UpdateSavedObjectTool'], {'type': type, 'id': id, 'attributes': json.loads(attributes)})


@mcp.tool(description='Delete a saved object by type and ID.')
async def DeleteSavedObjectTool(type: str, id: str) -> str:
    return await execute_tool(client, tools['DeleteSavedObjectTool'], {'type': type, 'id': id})


@mcp.tool(description='Bulk retrieve multiple saved objects.')
async def BulkGetSavedObjectsTool(objects: str) -> str:
    return await execute_tool(client, tools['BulkGetSavedObjectsTool'], {'objects': json.loads(objects)})


@mcp.tool(description='Export saved objects as NDJSON.')
async def ExportSavedObjectsTool(type: Optional[str] = None, objects: Optional[str] = None) -> str:
    args = {}
    if type: args['type'] = json.loads(type)
    if objects: args['objects'] = json.loads(objects)
    return await execute_tool(client, tools['ExportSavedObjectsTool'], args)


@mcp.tool(description='Import saved objects from NDJSON data.')
async def ImportSavedObjectsTool(ndjson: str, overwrite: Optional[bool] = None) -> str:
    args = {'ndjson': ndjson}
    if overwrite is not None: args['overwrite'] = overwrite
    return await execute_tool(client, tools['ImportSavedObjectsTool'], args)
