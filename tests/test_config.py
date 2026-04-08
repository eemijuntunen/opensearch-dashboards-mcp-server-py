# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Tests for DashboardsConfig and DashboardsClient initialization."""

import os
import pytest

from dashboards import DashboardsConfig, DashboardsClient


class TestDashboardsConfig:
    """Tests for configuration loading."""

    def test_from_env_defaults(self, monkeypatch):
        monkeypatch.delenv('OSD_URL', raising=False)
        monkeypatch.delenv('OSD_USERNAME', raising=False)
        config = DashboardsConfig.from_env()
        assert config.url == 'http://localhost:5601'
        assert config.auth_type == 'none'
        assert config.readonly is True

    def test_from_env_basic_auth(self, monkeypatch):
        monkeypatch.setenv('OSD_URL', 'https://my-cluster:5601')
        monkeypatch.setenv('OSD_USERNAME', 'admin')
        monkeypatch.setenv('OSD_PASSWORD', 'secret')
        monkeypatch.delenv('OSD_SIGV4', raising=False)
        config = DashboardsConfig.from_env()
        assert config.auth_type == 'basic'
        assert config.username == 'admin'

    def test_from_env_sigv4(self, monkeypatch):
        monkeypatch.setenv('OSD_SIGV4', 'true')
        monkeypatch.delenv('OSD_USERNAME', raising=False)
        config = DashboardsConfig.from_env()
        assert config.auth_type == 'sigv4'

    def test_from_env_readonly_false(self, monkeypatch):
        monkeypatch.setenv('OSD_READONLY', 'false')
        config = DashboardsConfig.from_env()
        assert config.readonly is False

    def test_from_env_tenant(self, monkeypatch):
        monkeypatch.setenv('OSD_TENANT', 'my-tenant')
        config = DashboardsConfig.from_env()
        assert config.tenant == 'my-tenant'

    def test_from_yaml(self):
        yaml_config = {
            'dashboards': {
                'url': 'https://prod:5601',
                'auth': {'type': 'basic', 'username': 'u', 'password': 'p'},
                'tenant': 'prod-tenant',
            },
            'opensearch': {'url': 'https://prod:9200'},
            'safety': {'readonly': False},
        }
        config = DashboardsConfig.from_yaml(yaml_config)
        assert config.url == 'https://prod:5601'
        assert config.auth_type == 'basic'
        assert config.tenant == 'prod-tenant'
        assert config.readonly is False
        assert config.opensearch_url == 'https://prod:9200'


class TestDashboardsClient:
    """Tests for client initialization."""

    def test_base_url_stripped(self):
        config = DashboardsConfig(url='http://localhost:5601/')
        client = DashboardsClient(config)
        assert client.base_url == 'http://localhost:5601'

    def test_aws_dashboards_url_derives_os_url(self):
        config = DashboardsConfig(url='https://domain.us-east-1.es.amazonaws.com/_dashboards')
        client = DashboardsClient(config)
        assert client._os_url == 'https://domain.us-east-1.es.amazonaws.com'

    def test_explicit_os_url(self):
        config = DashboardsConfig(url='http://localhost:5601', opensearch_url='http://os:9200')
        client = DashboardsClient(config)
        assert client._os_url == 'http://os:9200'

    def test_default_os_url(self):
        config = DashboardsConfig(url='http://localhost:5601')
        client = DashboardsClient(config)
        assert client._os_url == 'http://localhost:9200'
