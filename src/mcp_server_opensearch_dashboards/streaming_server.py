# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Streaming (SSE/Streamable HTTP) transport for the OpenSearch Dashboards MCP Server."""

import logging

from mcp.server import Server
from mcp.types import TextContent, Tool

from dashboards import DashboardsClient, DashboardsConfig
from tools.tool_filter import build_registry, filter_tools
from tools.tool_executor import execute_tool
from tools.plugin_detector import detect_plugins


logger = logging.getLogger(__name__)


async def serve(host: str = '0.0.0.0', port: int = 8766, config_file_path: str = '') -> None:
    """Start the MCP server with streaming transport."""
    server = Server('opensearch-dashboards-mcp-server')

    # Initialize Dashboards client
    if config_file_path:
        import yaml
        with open(config_file_path) as f:
            config = DashboardsConfig.from_yaml(yaml.safe_load(f))
    else:
        config = DashboardsConfig.from_env()

    client = DashboardsClient(config)

    # Build and filter tool registry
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
            result = await execute_tool(client, tool_info, arguments)
            return [TextContent(type='text', text=result)]
        except Exception as e:
            logger.error(f'Tool execution error: {e}')
            return [TextContent(type='text', text=f'Error: {str(e)}')]

    logger.info(f'Starting streaming server on {host}:{port} with {len(tools)} tools')

    from aiohttp import web

    app = web.Application()

    # SSE endpoint
    async def handle_sse(request):
        # TODO: Implement SSE transport
        return web.Response(text='SSE transport not yet implemented', status=501)

    app.router.add_get('/sse', handle_sse)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host, port)
    await site.start()
    logger.info(f'Streaming server listening on {host}:{port}')

    # Keep running
    import asyncio
    try:
        await asyncio.Event().wait()
    finally:
        await runner.cleanup()
        await client.close()
