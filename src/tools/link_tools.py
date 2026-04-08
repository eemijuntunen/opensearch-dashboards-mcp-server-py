# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Deep linking tools for Discover and Dashboard URLs — aligned with OSD-MCP RFC."""

from urllib.parse import urlencode, quote

LINK_TOOLS = {
    'link_discover': {
        'display_name': 'link_discover',
        'description': (
            'Generate a deep link to Discover with a prefilled query, data view, and time range.'
        ),
        'method': 'LOCAL',
        'path': '',
        'input_schema': {
            'type': 'object',
            'properties': {
                'dataviewId': {
                    'type': 'string',
                    'description': 'Index pattern / data view ID',
                },
                'query': {
                    'type': 'string',
                    'description': 'PPL or DQL query to prefill',
                },
                'language': {
                    'type': 'string',
                    'description': 'Query language: PPL or DQL (default PPL)',
                    'default': 'PPL',
                },
                'time': {
                    'type': 'object',
                    'description': 'Time range {"from": "now-24h", "to": "now"}',
                    'properties': {
                        'from': {'type': 'string'},
                        'to': {'type': 'string'},
                    },
                },
            },
            'required': ['dataviewId'],
        },
    },
    'link_dashboard': {
        'display_name': 'link_dashboard',
        'description': (
            'Generate a deep link to a Dashboard with optional panel focus, '
            'template variables, and time range.'
        ),
        'method': 'LOCAL',
        'path': '',
        'input_schema': {
            'type': 'object',
            'properties': {
                'uid': {
                    'type': 'string',
                    'description': 'Dashboard saved object ID',
                },
                'panelId': {
                    'type': 'string',
                    'description': 'Optional panel ID to focus',
                },
                'vars': {
                    'type': 'object',
                    'description': 'Template variable key-value pairs',
                },
                'time': {
                    'type': 'object',
                    'description': 'Time range {"from": "now-24h", "to": "now"}',
                    'properties': {
                        'from': {'type': 'string'},
                        'to': {'type': 'string'},
                    },
                },
            },
            'required': ['uid'],
        },
    },
}


def generate_discover_link(base_url: str, args: dict) -> str:
    """Build a Discover deep link URL."""
    params = {}
    if args.get('dataviewId'):
        params['indexPattern'] = args['dataviewId']
    if args.get('query'):
        lang = args.get('language', 'PPL')
        params['query'] = f'{lang}:{args["query"]}'
    time = args.get('time', {})
    if time.get('from'):
        params['from'] = time['from']
    if time.get('to'):
        params['to'] = time['to']
    return f'{base_url}/app/discover#/?{urlencode(params, quote_via=quote)}'


def generate_dashboard_link(base_url: str, args: dict) -> str:
    """Build a Dashboard deep link URL."""
    uid = args['uid']
    url = f'{base_url}/app/dashboards#/view/{uid}'
    params = {}
    time = args.get('time', {})
    if time.get('from'):
        params['from'] = time['from']
    if time.get('to'):
        params['to'] = time['to']
    if args.get('panelId'):
        params['panelId'] = args['panelId']
    for k, v in (args.get('vars') or {}).items():
        params[f'var-{k}'] = v
    if params:
        url += f'?{urlencode(params, quote_via=quote)}'
    return url
