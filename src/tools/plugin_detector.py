# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Auto-detect installed Dashboards plugins and enable matching tool categories."""

import logging
from typing import Set

from dashboards import DashboardsClient


logger = logging.getLogger(__name__)

# Map plugin IDs (from /api/status) to tool category names
PLUGIN_TO_CATEGORY = {
    'alertingDashboards': 'alerting',
    'anomalyDetectionDashboards': 'anomaly_detection',
    'observabilityDashboards': 'observability',
    'indexManagementDashboards': 'index_management',
    'securityDashboards': 'security',
    'workspace': 'workspaces',
    'customImportMapDashboards': 'maps',
    'dataImporter': 'data_importer',
    'home': 'sample_data',
}


async def detect_plugins(client: DashboardsClient) -> Set[str]:
    """Detect installed plugins and return matching tool categories.

    Args:
        client: The Dashboards HTTP client.

    Returns:
        Set of category names that should be enabled based on installed plugins.
    """
    detected = set()
    try:
        status = await client.health_check()
        plugin_statuses = status.get('status', {}).get('statuses', [])
        plugin_ids = set()
        for plugin in plugin_statuses:
            plugin_id = plugin.get('id', '').replace('plugin:', '')
            plugin_ids.add(plugin_id)

        for plugin_id, category in PLUGIN_TO_CATEGORY.items():
            if plugin_id in plugin_ids:
                detected.add(category)
                logger.info(f'Detected plugin: {plugin_id} -> enabling category: {category}')

    except Exception as e:
        logger.warning(f'Could not detect plugins: {e}. Only core tools will be available.')

    return detected
