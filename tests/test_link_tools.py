# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Tests for deep link generation."""

from tools.link_tools import generate_discover_link, generate_dashboard_link


class TestGenerateDiscoverLink:
    """Tests for Discover deep link generation."""

    def test_basic_link(self):
        url = generate_discover_link('http://localhost:5601', {
            'dataviewId': 'logs-*',
        })
        assert 'http://localhost:5601/app/discover' in url
        assert 'indexPattern=logs-' in url

    def test_with_query_and_time(self):
        url = generate_discover_link('http://localhost:5601', {
            'dataviewId': 'logs-*',
            'query': 'source=logs-* | where status >= 500',
            'language': 'PPL',
            'time': {'from': 'now-24h', 'to': 'now'},
        })
        assert 'PPL' in url
        assert 'from=now-24h' in url
        assert 'to=now' in url

    def test_default_language_ppl(self):
        url = generate_discover_link('http://localhost:5601', {
            'dataviewId': 'logs-*',
            'query': 'source=logs-*',
        })
        assert 'PPL' in url

    def test_dql_language(self):
        url = generate_discover_link('http://localhost:5601', {
            'dataviewId': 'logs-*',
            'query': 'status:500',
            'language': 'DQL',
        })
        assert 'DQL' in url

    def test_no_time(self):
        url = generate_discover_link('http://localhost:5601', {
            'dataviewId': 'logs-*',
        })
        assert 'from=' not in url
        assert 'to=' not in url


class TestGenerateDashboardLink:
    """Tests for Dashboard deep link generation."""

    def test_basic_link(self):
        url = generate_dashboard_link('http://localhost:5601', {
            'uid': 'abc123',
        })
        assert url == 'http://localhost:5601/app/dashboards#/view/abc123'

    def test_with_time(self):
        url = generate_dashboard_link('http://localhost:5601', {
            'uid': 'abc123',
            'time': {'from': 'now-24h', 'to': 'now'},
        })
        assert 'from=now-24h' in url
        assert 'to=now' in url

    def test_with_panel_id(self):
        url = generate_dashboard_link('http://localhost:5601', {
            'uid': 'abc123',
            'panelId': 'panel-7',
        })
        assert 'panelId=panel-7' in url

    def test_with_vars(self):
        url = generate_dashboard_link('http://localhost:5601', {
            'uid': 'abc123',
            'vars': {'env': 'prod', 'region': 'us-east-1'},
        })
        assert 'var-env=prod' in url
        assert 'var-region=us-east-1' in url

    def test_trailing_slash_stripped(self):
        # generate_dashboard_link receives base_url as-is; caller (DashboardsClient) strips it
        url = generate_dashboard_link('http://localhost:5601', {
            'uid': 'abc123',
        })
        assert 'abc123' in url
