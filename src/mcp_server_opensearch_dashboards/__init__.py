# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

import argparse
import asyncio
import logging


def main() -> None:
    """Main entry point for the OpenSearch Dashboards MCP Server."""
    parser = argparse.ArgumentParser(description='OpenSearch Dashboards MCP Server')
    parser.add_argument(
        '--transport', choices=['stdio', 'stream'], default='stdio',
        help='Transport type (stdio or stream)',
    )
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind to (streaming only)')
    parser.add_argument('--port', type=int, default=8766, help='Port to listen on (streaming only)')
    parser.add_argument('--config', dest='config_file_path', default='', help='Path to YAML config')
    parser.add_argument('--debug', action='store_true', help='Enable debug logging')
    parser.add_argument('--tenant', default='', help='Default tenant/space binding')
    parser.add_argument('--enable-write', action='store_true', help='Enable write operations (default: readonly)')
    parser.add_argument('--sigv4', action='store_true', help='Use AWS SigV4 authentication')
    parser.add_argument('--aws-region', default='', help='AWS region for SigV4')

    args, _ = parser.parse_known_args()

    log_level = logging.DEBUG if args.debug else logging.INFO
    logging.basicConfig(level=log_level, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    logger = logging.getLogger(__name__)
    logger.info('Starting OpenSearch Dashboards MCP server...')

    from .stdio_server import serve as serve_stdio
    from .streaming_server import serve as serve_streaming

    if args.transport == 'stdio':
        asyncio.run(serve_stdio(config_file_path=args.config_file_path))
    else:
        asyncio.run(serve_streaming(
            host=args.host, port=args.port, config_file_path=args.config_file_path,
        ))


if __name__ == '__main__':
    main()
