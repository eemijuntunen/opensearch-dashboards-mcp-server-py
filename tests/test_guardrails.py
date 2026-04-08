# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Tests for safety guardrails: time-range enforcement, row/byte caps, query validation."""

from tools.guardrails import (
    GuardrailConfig,
    validate_ppl_query,
    enforce_row_cap,
    enforce_byte_cap,
)


class TestValidatePplQuery:
    """Tests for PPL query validation."""

    def test_no_time_range_warns(self):
        warnings = validate_ppl_query('source=logs-*', None, GuardrailConfig())
        assert any('No time range' in w for w in warnings)

    def test_time_arg_suppresses_warning(self):
        warnings = validate_ppl_query(
            'source=logs-*', {'from': 'now-1h', 'to': 'now'}, GuardrailConfig()
        )
        assert not any('No time range' in w for w in warnings)

    def test_time_in_query_suppresses_warning(self):
        query = 'source=logs-* | where @timestamp > "2025-01-01"'
        warnings = validate_ppl_query(query, None, GuardrailConfig())
        assert not any('No time range' in w for w in warnings)

    def test_span_timestamp_suppresses_warning(self):
        query = 'source=logs-* | stats count by span(@timestamp, 1h)'
        warnings = validate_ppl_query(query, None, GuardrailConfig())
        assert not any('No time range' in w for w in warnings)

    def test_unbounded_source_star_warns(self):
        warnings = validate_ppl_query('source=*', None, GuardrailConfig())
        assert any('Unbounded' in w for w in warnings)

    def test_source_with_pattern_no_unbounded_warning(self):
        warnings = validate_ppl_query(
            'source=logs-* | where status=500',
            {'from': 'now-1h', 'to': 'now'},
            GuardrailConfig(),
        )
        assert not any('Unbounded' in w for w in warnings)

    def test_time_range_not_required(self):
        config = GuardrailConfig(require_time_range=False)
        warnings = validate_ppl_query('source=logs-*', None, config)
        assert not any('No time range' in w for w in warnings)


class TestEnforceRowCap:
    """Tests for row cap enforcement."""

    def test_under_cap_unchanged(self):
        result = {'rows': list(range(10))}
        enforced = enforce_row_cap(result, 100)
        assert len(enforced['rows']) == 10
        assert 'warnings' not in enforced

    def test_over_cap_truncated(self):
        result = {'rows': list(range(200))}
        enforced = enforce_row_cap(result, 50)
        assert len(enforced['rows']) == 50
        assert any('truncated' in w.lower() for w in enforced['warnings'])

    def test_datarows_key(self):
        result = {'datarows': list(range(100))}
        enforced = enforce_row_cap(result, 10)
        # datarows is checked but rows key is set
        assert 'rows' in enforced

    def test_empty_rows(self):
        result = {'rows': []}
        enforced = enforce_row_cap(result, 100)
        assert len(enforced['rows']) == 0


class TestEnforceByteCap:
    """Tests for byte cap enforcement."""

    def test_under_cap_unchanged(self):
        data = '{"small": true}'
        assert enforce_byte_cap(data, 1000) == data

    def test_over_cap_truncated(self):
        data = 'x' * 200
        result = enforce_byte_cap(data, 50)
        assert 'truncated' in result.lower()
        assert len(result.encode('utf-8')) < 200 + 100  # original + warning overhead

    def test_exact_cap(self):
        data = 'x' * 100
        result = enforce_byte_cap(data, 100)
        assert result == data
