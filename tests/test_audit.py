# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Tests for audit logging."""

import json
import logging

from tools.audit import AuditLogger


class TestAuditLogger:
    """Tests for structured audit logging."""

    def test_log_read(self, caplog):
        audit = AuditLogger(actor='test-user', tenant='test-tenant')
        with caplog.at_level(logging.INFO, logger='osd_mcp.audit'):
            audit.log_tool_call(
                tool='ListSavedObjectsTool',
                target={'type': 'dashboard'},
                action='read',
                duration_ms=42.5,
                bytes_returned=1024,
            )
        assert len(caplog.records) == 1
        entry = json.loads(caplog.records[0].message)
        assert entry['actor'] == 'test-user'
        assert entry['tenant'] == 'test-tenant'
        assert entry['tool'] == 'ListSavedObjectsTool'
        assert entry['action'] == 'read'
        assert entry['durationMs'] == 42.5

    def test_log_write_with_preview(self, caplog):
        audit = AuditLogger(actor='user', tenant='t')
        with caplog.at_level(logging.INFO, logger='osd_mcp.audit'):
            audit.log_tool_call(
                tool='patch_saved_object',
                action='write',
                preview=True,
            )
        entry = json.loads(caplog.records[0].message)
        assert entry['preview'] is True

    def test_log_error(self, caplog):
        audit = AuditLogger()
        with caplog.at_level(logging.INFO, logger='osd_mcp.audit'):
            audit.log_tool_call(
                tool='run_ppl',
                action='read',
                result='error',
                error='timeout',
            )
        entry = json.loads(caplog.records[0].message)
        assert entry['result'] == 'error'
        assert entry['error'] == 'timeout'

    def test_log_denied(self, caplog):
        audit = AuditLogger()
        with caplog.at_level(logging.INFO, logger='osd_mcp.audit'):
            audit.log_tool_call(
                tool='CreateSavedObjectTool',
                action='write',
                result='denied',
                error='Readonly mode',
            )
        entry = json.loads(caplog.records[0].message)
        assert entry['result'] == 'denied'
