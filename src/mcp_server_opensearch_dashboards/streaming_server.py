# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Streaming (SSE/Streamable HTTP) transport for the OpenSearch Dashboards MCP Server."""

import json
import logging

from mcp.server import Server
from mcp.types import TextContent, Tool, Resource

from dashboards import DashboardsClient, DashboardsConfig
from tools.tool_filter import build_registry, filter_tools
from tools.tool_executor import execute_tool
from tools.plugin_detector import detect_plugins
from tools.guardrails import GuardrailConfig
from tools.audit import AuditLogger
from tools.scopes import ScopeChecker
from tools import resources


logger = logging.getLogger(__name__)


async def serve(host: str = '0.0.0.0', port: int = 8766, config_file_path: str = '') -> None:
    """Start the MCP server with streaming transport."""
    server = Server('opensearch-dashboards-mcp-server')

    if config_file_path:
        import yaml
        with open(config_file_path) as f:
            config = DashboardsConfig.from_yaml(yaml.safe_load(f))
    else:
        config = DashboardsConfig.from_env()

    client = DashboardsClient(config)
    audit = AuditLogger(tenant=config.tenant)
    scope_checker = ScopeChecker()
    guardrails = GuardrailConfig()

    registry = build_registry()
    detected = await detect_plugins(client)
    tools = filter_tools(registry, detected_plugin_categories=detected, config_file_path=config_file_path)

    @server.list_tools()
    async def list_tools() -> list[Tool]:
        return [
            Tool(
                name=info['display_name'],
                description=info['description'],
                inputSchema=info['input_schema'],
            )
            for info in tools.values()
        ]

    @server.call_tool()
    async def call_tool(name: str, arguments: dict) -> list[TextContent]:
        tool_info = None
        for info in tools.values():
            if info['display_name'] == name:
                tool_info = info
                break

        if not tool_info:
            return [TextContent(type='text', text=f'Unknown tool: {name}')]

        try:
            result = await execute_tool(
                client, tool_info, arguments,
                audit=audit,
                scope_checker=scope_checker,
                readonly=config.readonly,
                guardrail_config=guardrails,
            )
            return [TextContent(type='text', text=result)]
        except Exception as e:
            logger.error(f'Tool execution error: {e}')
            return [TextContent(type='text', text=f'Error: {str(e)}')]

    @server.list_resources()
    async def list_resources() -> list[Resource]:
        return [
            Resource(
                uri=f'osd://workspace.summary/{config.tenant or "default"}',
                name='Workspace Summary',
                description='Counts of dashboards, visualizations, saved searches, data views',
                mimeType='application/json',
            ),
            Resource(
                uri='osd://dashboard.summary/{id}',
                name='Dashboard Summary',
                description='Compact dashboard summary: title, panel types, time range',
                mimeType='application/json',
            ),
            Resource(
                uri='osd://dataview.fields/{id}',
                name='Data View Fields',
                description='Field list with type, searchable/aggregable flags',
                mimeType='application/json',
            ),
            Resource(
                uri='osd://index.sample/{index}',
                name='Index Sample',
                description='Sample documents for schema inference',
                mimeType='application/json',
            ),
        ]

    @server.read_resource()
    async def read_resource(uri: str) -> str:
        uri_str = str(uri)
        try:
            if 'workspace.summary' in uri_str:
                data = await resources.workspace_summary(client, config.tenant)
            elif 'dashboard.summary/' in uri_str:
                dashboard_id = uri_str.split('dashboard.summary/')[-1]
                data = await resources.dashboard_summary(client, dashboard_id)
            elif 'dataview.fields/' in uri_str:
                dv_id = uri_str.split('dataview.fields/')[-1]
                data = await resources.dataview_fields(client, dv_id)
            elif 'index.sample/' in uri_str:
                index = uri_str.split('index.sample/')[-1]
                data = await resources.index_sample(client, index)
            else:
                data = {'error': f'Unknown resource: {uri_str}'}
        except Exception as e:
            data = {'error': str(e)}
        return json.dumps(data, indent=2, default=str)

    logger.info(f'Starting streaming server on {host}:{port} with {len(tools)} tools')

    from aiohttp import web

    app = web.Application()

    async def handle_sse(request):
        return web.Response(text='SSE transport not yet implemented', status=501)

    app.router.add_get('/sse', handle_sse)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host, port)
    await site.start()
    logger.info(f'Streaming server listening on {host}:{port}')

    import asyncio
    try:
        await asyncio.Event().wait()
    finally:
        await runner.cleanup()
        await client.close()
