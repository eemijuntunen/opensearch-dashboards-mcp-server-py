# Copyright OpenSearch Contributors
# SPDX-License-Identifier: Apache-2.0

"""Tool filtering by category, env vars, and config file."""

import logging
import os
from typing import Optional

import yaml

from tools import TOOL_CATEGORIES, DEFAULT_ENABLED_CATEGORIES
from tools.core_tools import CORE_TOOLS
from tools.query_tools import QUERY_TOOLS
from tools.ergonomic_tools import ERGONOMIC_TOOLS
from tools.link_tools import LINK_TOOLS
from tools.observability_tools import OBSERVABILITY_TOOLS


logger = logging.getLogger(__name__)

# Global tool registry — populated at startup
TOOL_REGISTRY: dict = {}


def build_registry() -> dict:
    """Build the full tool registry from all tool definitions."""
    registry = {}
    registry.update(CORE_TOOLS)
    registry.update(QUERY_TOOLS)
    registry.update(ERGONOMIC_TOOLS)
    registry.update(LINK_TOOLS)
    registry.update(OBSERVABILITY_TOOLS)
    return registry


def load_yaml_config(path: Optional[str]) -> Optional[dict]:
    """Load YAML config file if it exists."""
    if not path or not os.path.exists(path):
        return None
    try:
        with open(path) as f:
            return yaml.safe_load(f)
    except Exception as e:
        logger.warning(f'Could not load config file {path}: {e}')
        return None


def filter_tools(
    registry: dict,
    enabled_categories: Optional[list[str]] = None,
    disabled_categories: Optional[list[str]] = None,
    detected_plugin_categories: Optional[set[str]] = None,
    config_file_path: str = '',
) -> dict:
    """Filter the tool registry based on categories and config.

    Args:
        registry: Full tool registry.
        enabled_categories: Explicitly enabled categories.
        disabled_categories: Explicitly disabled categories.
        detected_plugin_categories: Categories detected from installed plugins.
        config_file_path: Path to YAML config file.

    Returns:
        Filtered tool registry.
    """
    # Start with defaults
    active_categories = set(DEFAULT_ENABLED_CATEGORIES)

    # Add explicitly enabled categories
    if enabled_categories:
        active_categories.update(enabled_categories)

    # Remove explicitly disabled categories
    if disabled_categories:
        active_categories -= set(disabled_categories)

    # Add auto-detected plugin categories
    if detected_plugin_categories:
        active_categories.update(detected_plugin_categories)

    # Apply config file overrides
    config = load_yaml_config(config_file_path)
    if config:
        tool_filters = config.get('tool_filters', {})
        if 'enabled_categories' in tool_filters:
            active_categories.update(tool_filters['enabled_categories'])
        if 'disabled_categories' in tool_filters:
            active_categories -= set(tool_filters['disabled_categories'])

    # Apply env var overrides
    env_enabled = os.getenv('OSD_ENABLED_CATEGORIES', '')
    env_disabled = os.getenv('OSD_DISABLED_CATEGORIES', '')
    if env_enabled:
        active_categories.update(c.strip() for c in env_enabled.split(','))
    if env_disabled:
        active_categories -= set(c.strip() for c in env_disabled.split(','))

    # Resolve category names to tool names
    allowed_tools = set()
    for category in active_categories:
        if category in TOOL_CATEGORIES:
            allowed_tools.update(TOOL_CATEGORIES[category])
        else:
            logger.warning(f"Unknown category: '{category}'")

    # Filter registry
    filtered = {k: v for k, v in registry.items() if k in allowed_tools}
    logger.info(f'Enabled {len(filtered)} tools from categories: {sorted(active_categories)}')
    return filtered
