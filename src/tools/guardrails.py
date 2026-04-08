# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Safety guardrails: time-range enforcement, row/byte caps, dry-run support."""

import json
import logging
import re
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)

# Matches unbounded source=* without a time filter
UNBOUNDED_PATTERN = re.compile(r'source\s*=\s*\S+', re.IGNORECASE)
TIME_FILTER_PATTERN = re.compile(
    r'where\s+.*@?timestamp|span\s*\(\s*@?timestamp', re.IGNORECASE
)


@dataclass
class GuardrailConfig:
    """Safety guardrail configuration."""

    max_rows: int = 5000
    max_bytes: int = 5 * 1024 * 1024  # 5 MB
    require_time_range: bool = True
    default_time_from: str = 'now-1h'
    default_time_to: str = 'now'


def validate_ppl_query(query: str, time: Optional[dict], config: GuardrailConfig) -> list[str]:
    """Validate a PPL query against safety guardrails.

    Returns a list of warnings/errors. Empty list means the query is safe.
    """
    warnings = []

    # Check for unbounded queries without time filter
    if config.require_time_range:
        has_time_arg = time and time.get('from')
        has_time_in_query = bool(TIME_FILTER_PATTERN.search(query))
        if not has_time_arg and not has_time_in_query:
            warnings.append(
                f'No time range specified. Defaulting to {config.default_time_from} .. '
                f'{config.default_time_to}. Pass "time" parameter to override.'
            )

    # Warn on source=* without filters
    if re.search(r'source\s*=\s*\*\s*$', query, re.IGNORECASE):
        warnings.append('Unbounded "source=*" detected. Add filters to reduce scan scope.')

    return warnings


def enforce_row_cap(result: dict, max_rows: int) -> dict:
    """Truncate result rows to max_rows and add a warning if truncated."""
    rows = result.get('rows') or result.get('datarows') or []
    if len(rows) > max_rows:
        result['rows'] = rows[:max_rows]
        result.setdefault('warnings', []).append(
            f'Result truncated from {len(rows)} to {max_rows} rows.'
        )
    return result


def enforce_byte_cap(result_str: str, max_bytes: int) -> str:
    """Truncate response if it exceeds max_bytes."""
    if len(result_str.encode('utf-8')) > max_bytes:
        truncated = result_str.encode('utf-8')[:max_bytes].decode('utf-8', errors='ignore')
        warning = json.dumps({'warning': f'Response truncated to {max_bytes} bytes.'})
        return truncated + '\n' + warning
    return result_str
