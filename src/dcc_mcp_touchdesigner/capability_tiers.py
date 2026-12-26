"""Tool-level capability tier declarations for TouchDesigner MCP tools.

All 22 registered tools are declared honestly against
``dcc_mcp_core.host.capability_tier``:

- Outside a live TouchDesigner session (no ``td`` module), every tool is
  ``host_limited`` because TouchDesigner has no native headless ``.toe``
  execution mode and no offline alternative tool exists.
- Inside a live TouchDesigner session, tools remain ``untested`` until backed
  by a real TouchDesigner GUI round-trip verification receipt. No tool is
  claimed ``verified`` without that evidence.
"""

from __future__ import annotations

import sys
from typing import Any, Optional

from dcc_mcp_core.host.capability_tier import (
    CAPABILITY_TIER_ERROR_CODE,
    CapabilityAssessment,
    CapabilityTier,
    HostContext,
    ToolCapabilityRegistry,
    ToolCapabilityRule,
    build_host_limited_error,
)

from dcc_mcp_touchdesigner._host_info import touchdesigner_release

HOST_ID = "touchdesigner"
HEADLESS_HOST_VERSION = "headless"

_HEADLESS_LIMITATION = (
    "TouchDesigner Python API ('td') is unavailable outside a live TouchDesigner session; "
    "TouchDesigner has no native headless .toe execution mode and no alternative tool can "
    "execute this operation offline."
)
_UNTESTED_LIMITATION = "Not yet verified against a live TouchDesigner GUI session with a round-trip acceptance receipt."
_UNTESTED_LIMITATION_OVERRIDES: dict[str, str] = {
    "inspect_network_errors": (
        "Not yet verified against a live TouchDesigner GUI session with a round-trip acceptance receipt. "
        "Errors raised inside scriptOP callbacks are not guaranteed to appear in OP.errors or OP.warnings."
    ),
}

REGISTERED_TOOL_NAMES: tuple[str, ...] = (
    "capture_top",
    "connect_operators",
    "create_operator",
    "delete_operator",
    "disconnect_operator_input",
    "get_dat_content",
    "get_op_parameters",
    "get_project_info",
    "get_timeline_state",
    "inspect_connections",
    "inspect_network_errors",
    "inspect_operator",
    "list_operators",
    "open_project",
    "profile_cook_times",
    "pulse_op_parameter",
    "save_project",
    "set_dat_content",
    "set_op_parameter",
    "set_operator_flags",
    "set_operator_layout",
    "set_timeline_state",
)


def _build_registry() -> ToolCapabilityRegistry:
    rules: list[ToolCapabilityRule] = []
    for tool_name in REGISTERED_TOOL_NAMES:
        rules.append(
            ToolCapabilityRule(
                tool=tool_name,
                tier=CapabilityTier.HOST_LIMITED,
                host=HOST_ID,
                host_version=HEADLESS_HOST_VERSION,
                limitation=_HEADLESS_LIMITATION,
            )
        )
        rules.append(
            ToolCapabilityRule(
                tool=tool_name,
                tier=CapabilityTier.UNTESTED,
                host=HOST_ID,
                limitation=_UNTESTED_LIMITATION_OVERRIDES.get(tool_name, _UNTESTED_LIMITATION),
            )
        )
    return ToolCapabilityRegistry(rules)


_CAPABILITY_REGISTRY = _build_registry()


def touchdesigner_capability_registry() -> ToolCapabilityRegistry:
    """Return the shared TouchDesigner :class:`ToolCapabilityRegistry`."""
    return _CAPABILITY_REGISTRY


def touchdesigner_host_context(
    *,
    host_version: Optional[str] = None,
    platform: Optional[str] = None,
) -> HostContext:
    """Resolve the active TouchDesigner host context without raising outside TD."""
    resolved_platform = sys.platform if platform is None else platform
    if host_version is not None:
        return HostContext(host=HOST_ID, version=host_version, platform=resolved_platform)
    try:
        import td
    except ModuleNotFoundError as exc:
        if exc.name == "td":
            return HostContext(host=HOST_ID, version=HEADLESS_HOST_VERSION, platform=resolved_platform)
        raise
    app = getattr(td, "app", None)
    detected = touchdesigner_release(app) if app is not None else "unknown"
    return HostContext(host=HOST_ID, version=detected or "unknown", platform=resolved_platform)


def assess_tool_capability(
    tool: str,
    *,
    host_version: Optional[str] = None,
    platform: Optional[str] = None,
    context: Optional[HostContext] = None,
) -> CapabilityAssessment:
    """Resolve the declared capability tier for ``tool`` in the active context."""
    host_context = (
        context if context is not None else touchdesigner_host_context(host_version=host_version, platform=platform)
    )
    return _CAPABILITY_REGISTRY.assess(tool, host_context)


def touchdesigner_capability_declarations(
    *,
    host_version: Optional[str] = None,
    platform: Optional[str] = None,
    context: Optional[HostContext] = None,
) -> dict[str, Any]:
    """Return a JSON-serializable tool capability tier declaration snapshot."""
    host_context = (
        context if context is not None else touchdesigner_host_context(host_version=host_version, platform=platform)
    )
    return _CAPABILITY_REGISTRY.declarations(host_context)


def build_touchdesigner_host_limited_error(
    tool: str,
    *,
    reason: Optional[str] = None,
    message: Optional[str] = None,
    alternative_tool: Optional[str] = None,
    context: Optional[HostContext] = None,
) -> dict[str, Any]:
    """Build the canonical ``host_limited`` error payload for a TouchDesigner tool.

    Uses ``assessment.error_payload()`` when the static registry marks the tool
    as ``host_limited`` in the active context, and falls back to
    ``build_host_limited_error()`` for runtime API gaps inside a live session.
    Preserves ``context["host_limited"]`` and ``context["reason"]`` for
    existing adapter consumers.
    """
    host_context = context if context is not None else touchdesigner_host_context()
    assessment = _CAPABILITY_REGISTRY.assess(tool, host_context)
    if assessment.tier is CapabilityTier.HOST_LIMITED:
        payload = assessment.error_payload(message=message)
        if reason:
            payload["context"]["limitation"] = reason
            if message is None:
                payload["message"] = f"{tool} is host_limited on {HOST_ID}: {reason}"
    else:
        payload = build_host_limited_error(
            tool,
            HOST_ID,
            limitation=reason or assessment.limitation,
            alternative_tool=alternative_tool or assessment.alternative_tool,
            host_version=host_context.version,
            platform=host_context.platform,
            message=message,
        )
    payload["context"]["host_limited"] = True
    payload["context"]["reason"] = payload["context"]["limitation"]
    return payload


__all__ = [
    "CAPABILITY_TIER_ERROR_CODE",
    "HEADLESS_HOST_VERSION",
    "HOST_ID",
    "REGISTERED_TOOL_NAMES",
    "assess_tool_capability",
    "build_touchdesigner_host_limited_error",
    "touchdesigner_capability_declarations",
    "touchdesigner_capability_registry",
    "touchdesigner_host_context",
]
