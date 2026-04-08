# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Tool registry and category definitions for OpenSearch Dashboards MCP Server."""

TOOL_CATEGORIES = {
    'core_tools': [
        'DashboardsHealthTool',
        'ListSavedObjectsTool',
        'GetSavedObjectTool',
        'CreateSavedObjectTool',
        'UpdateSavedObjectTool',
        'DeleteSavedObjectTool',
        'BulkGetSavedObjectsTool',
        'ExportSavedObjectsTool',
        'ImportSavedObjectsTool',
        'ListDashboardsTool',
        'GetDashboardTool',
        'CreateDashboardTool',
        'UpdateDashboardTool',
        'DeleteDashboardTool',
        'ListVisualizationsTool',
        'GetVisualizationTool',
        'CreateVisualizationTool',
        'UpdateVisualizationTool',
        'DeleteVisualizationTool',
        'ListIndexPatternsTool',
        'GetIndexPatternTool',
        'CreateIndexPatternTool',
        'UpdateIndexPatternTool',
        'DeleteIndexPatternTool',
        'CreateShortUrlTool',
        'ResolveShortUrlTool',
    ],
    'query': [
        'run_ppl',
        'explain_ppl',
        'run_dql',
        'field_caps',
    ],
    'ergonomic': [
        'search_saved_objects',
        'get_saved_object_property',
        'patch_saved_object',
        'create_visualization_from_ppl',
    ],
    'links': [
        'link_discover',
        'link_dashboard',
    ],
    'alerting': [
        'ListMonitorsTool',
        'CreateMonitorTool',
        'GetMonitorTool',
        'UpdateMonitorTool',
        'DeleteMonitorTool',
        'ExecuteMonitorTool',
        'GetAlertsTool',
        'AcknowledgeAlertsTool',
        'alerts_list',
        'alerts_ack',
    ],
    'anomaly_detection': [
        'ListDetectorsTool',
        'CreateDetectorTool',
        'GetDetectorTool',
        'UpdateDetectorTool',
        'DeleteDetectorTool',
        'StartDetectorTool',
        'StopDetectorTool',
        'GetAnomalyResultsTool',
    ],
    'observability': [
        'ListNotebooksTool',
        'CreateNotebookTool',
        'GetNotebookTool',
        'DeleteNotebookTool',
        'trace_find',
        'add_annotation',
    ],
    'index_management': [
        'ListPoliciesTool',
        'CreatePolicyTool',
        'GetPolicyTool',
        'DeletePolicyTool',
    ],
    'security': [
        'ListTenantsTool',
        'ListRolesTool',
        'ListRoleMappingsTool',
    ],
    'workspaces': [
        'ListWorkspacesTool',
        'GetWorkspaceTool',
        'CreateWorkspaceTool',
        'UpdateWorkspaceTool',
        'DeleteWorkspaceTool',
    ],
    'sample_data': [
        'ListSampleDataTool',
        'InstallSampleDataTool',
        'UninstallSampleDataTool',
    ],
    'data_importer': [
        'ListImportableIndicesTool',
        'ImportFileTool',
        'ImportTextTool',
        'PreviewImportTool',
    ],
}

# Default enabled categories
DEFAULT_ENABLED_CATEGORIES = ['core_tools', 'query', 'ergonomic', 'links']
