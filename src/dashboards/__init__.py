# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""HTTP client for OpenSearch Dashboards API."""

import logging
import os
from dataclasses import dataclass, field
from typing import Any, Optional

import httpx


logger = logging.getLogger(__name__)


@dataclass
class DashboardsConfig:
    """Configuration for connecting to OpenSearch Dashboards."""

    url: str = ''
    auth_type: str = 'none'  # basic | token | cookie | sigv4 | none
    username: str = ''
    password: str = ''
    api_token: str = ''
    session_cookie: str = ''
    verify_ssl: bool = True
    tenant: str = ''  # OpenSearch Security tenant/space binding
    readonly: bool = True  # Readonly mode by default
    opensearch_url: str = ''  # Direct OpenSearch URL for PPL/DQL/field_caps
    aws_region: str = ''  # AWS region for SigV4
    aws_profile: str = ''  # AWS profile for SigV4
    headers: dict = field(default_factory=dict)

    @classmethod
    def from_env(cls) -> 'DashboardsConfig':
        """Create config from environment variables."""
        sigv4 = os.getenv('OSD_SIGV4', 'false').lower() == 'true'
        return cls(
            url=os.getenv('OSD_URL', 'http://localhost:5601'),
            auth_type='sigv4' if sigv4 else
                       'basic' if os.getenv('OSD_USERNAME') else
                       'token' if os.getenv('OSD_API_TOKEN') else 'none',
            username=os.getenv('OSD_USERNAME', ''),
            password=os.getenv('OSD_PASSWORD', ''),
            api_token=os.getenv('OSD_API_TOKEN', ''),
            verify_ssl=os.getenv('OSD_VERIFY_SSL', 'true').lower() == 'true',
            tenant=os.getenv('OSD_TENANT', ''),
            readonly=os.getenv('OSD_READONLY', 'true').lower() != 'false',
            opensearch_url=os.getenv('OS_URL', ''),
            aws_region=os.getenv('AWS_REGION', os.getenv('AWS_DEFAULT_REGION', '')),
            aws_profile=os.getenv('AWS_PROFILE', ''),
        )

    @classmethod
    def from_yaml(cls, config: dict) -> 'DashboardsConfig':
        """Create config from parsed YAML dict."""
        dashboards = config.get('dashboards', {})
        auth = dashboards.get('auth', {})
        return cls(
            url=dashboards.get('url', 'http://localhost:5601'),
            auth_type=auth.get('type', 'none'),
            username=auth.get('username', ''),
            password=auth.get('password', ''),
            api_token=auth.get('token', ''),
            verify_ssl=dashboards.get('verify_ssl', True),
            tenant=dashboards.get('tenant', ''),
            readonly=config.get('safety', {}).get('readonly', True),
            opensearch_url=config.get('opensearch', {}).get('url', 'http://localhost:9200'),
            aws_region=config.get('aws', {}).get('region', ''),
            aws_profile=config.get('aws', {}).get('profile', ''),
        )


class DashboardsClient:
    """HTTP client for OpenSearch Dashboards REST API."""

    def __init__(self, config: DashboardsConfig):
        self.config = config
        self.base_url = config.url.rstrip('/')
        self._client: Optional[httpx.AsyncClient] = None
        self._os_client: Optional[httpx.AsyncClient] = None

        # For AWS managed domains: derive OpenSearch URL from Dashboards URL
        # AWS pattern: https://domain.region.es.amazonaws.com/_dashboards
        if not config.opensearch_url and '/_dashboards' in self.base_url:
            self._os_url = self.base_url.split('/_dashboards')[0]
        elif config.opensearch_url:
            self._os_url = config.opensearch_url.rstrip('/')
        else:
            self._os_url = 'http://localhost:9200'

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            kwargs: dict[str, Any] = {
                'base_url': self.base_url,
                'verify': self.config.verify_ssl,
                'headers': {'osd-xsrf': 'true', **self.config.headers},
                'timeout': 30.0,
            }
            # Tenant binding — sets the OpenSearch Security tenant header
            if self.config.tenant:
                kwargs['headers']['securitytenant'] = self.config.tenant
            if self.config.auth_type == 'basic':
                kwargs['auth'] = (self.config.username, self.config.password)
            elif self.config.auth_type == 'token':
                kwargs['headers']['Authorization'] = f'Bearer {self.config.api_token}'
            elif self.config.auth_type == 'cookie':
                kwargs['cookies'] = {'sid': self.config.session_cookie}
            elif self.config.auth_type == 'sigv4':
                from dashboards.sigv4 import SigV4Auth
                kwargs['auth'] = SigV4Auth(
                    region=self.config.aws_region, service='es',
                    profile=self.config.aws_profile,
                )

            self._client = httpx.AsyncClient(**kwargs)
        return self._client

    async def request(self, method: str, path: str, **kwargs) -> dict | str:
        """Make an authenticated request to the Dashboards API."""
        client = await self._get_client()
        response = await client.request(method, path, **kwargs)
        response.raise_for_status()
        content_type = response.headers.get('content-type', '')
        if 'application/json' in content_type:
            return response.json()
        elif response.content:
            return response.text
        return {}

    async def get(self, path: str, **kwargs) -> dict:
        return await self.request('GET', path, **kwargs)

    async def post(self, path: str, **kwargs) -> dict:
        return await self.request('POST', path, **kwargs)

    async def put(self, path: str, **kwargs) -> dict:
        return await self.request('PUT', path, **kwargs)

    async def delete(self, path: str, **kwargs) -> dict:
        return await self.request('DELETE', path, **kwargs)

    async def health_check(self) -> dict:
        """Check Dashboards server health and detect installed plugins."""
        return await self.get('/api/status')

    async def _get_os_client(self) -> httpx.AsyncClient:
        """Get or create the direct OpenSearch client."""
        if self._os_client is None:
            kwargs: dict[str, Any] = {
                'base_url': self._os_url,
                'verify': self.config.verify_ssl,
                'headers': {'Content-Type': 'application/json'},
                'timeout': 30.0,
            }
            if self.config.auth_type == 'basic' and self.config.username:
                kwargs['auth'] = (self.config.username, self.config.password)
            elif self.config.auth_type == 'sigv4':
                from dashboards.sigv4 import SigV4Auth
                kwargs['auth'] = SigV4Auth(
                    region=self.config.aws_region, service='es',
                    profile=self.config.aws_profile,
                )
            self._os_client = httpx.AsyncClient(**kwargs)
        return self._os_client

    async def os_request(self, method: str, path: str, **kwargs) -> dict | str:
        """Make a request directly to OpenSearch (for PPL, DQL, field_caps)."""
        client = await self._get_os_client()
        response = await client.request(method, path, **kwargs)
        response.raise_for_status()
        content_type = response.headers.get('content-type', '')
        if 'application/json' in content_type:
            return response.json()
        elif response.content:
            return response.text
        return {}

    async def os_get(self, path: str, **kwargs) -> dict | str:
        return await self.os_request('GET', path, **kwargs)

    async def os_post(self, path: str, **kwargs) -> dict | str:
        return await self.os_request('POST', path, **kwargs)

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None
        if self._os_client:
            await self._os_client.aclose()
            self._os_client = None
