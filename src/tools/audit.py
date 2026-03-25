# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Structured audit logging for every tool call."""

import json
import logging
import time
from typing import Any, Optional


logger = logging.getLogger('osd_mcp.audit')


class AuditLogger:
    """Emits structured audit log entries for tool calls."""

    def __init__(self, actor: str = '', tenant: str = ''):
        self.actor = actor
        self.tenant = tenant

    def log_tool_call(
        self,
        tool: str,
        target: Optional[dict] = None,
        action: str = 'read',
        preview: bool = False,
        result: str = 'success',
        duration_ms: float = 0,
        bytes_returned: int = 0,
        rows_scanned: int = 0,
        error: Optional[str] = None,
    ):
        entry = {
            'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            'actor': self.actor,
            'tenant': self.tenant,
            'tool': tool,
            'target': target or {},
            'action': action,
            'preview': preview,
            'result': result,
            'durationMs': round(duration_ms, 1),
            'bytesReturned': bytes_returned,
            'rowsScanned': rows_scanned,
        }
        if error:
            entry['error'] = error
        logger.info(json.dumps(entry))
