# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Stdio transport for the OpenSearch Dashboards MCP Server."""

import logging

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from dashboards import DashboardsClient, DashboardsConfig
from tools.tool_filter import build_registry, filter_tools
from tools.tool_executor import execute_tool
from tools.plugin_detector import detect_plugins


logger = logging.getLogger(__name__)


async def serve(config_file_path: str = '') -> None:
    """Start the MCP server with stdio transport."""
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
        # Find tool by display name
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

    logger.info(f'Starting stdio server with {len(tools)} tools')
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())

    await client.close()
