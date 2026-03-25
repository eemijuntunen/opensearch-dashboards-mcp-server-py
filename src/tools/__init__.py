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
    'alerting': [
        'ListMonitorsTool',
        'CreateMonitorTool',
        'GetMonitorTool',
        'UpdateMonitorTool',
        'DeleteMonitorTool',
        'ExecuteMonitorTool',
        'GetAlertsTool',
        'AcknowledgeAlertsTool',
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
DEFAULT_ENABLED_CATEGORIES = ['core_tools']
