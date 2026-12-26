"""Inspect bounded recursive TouchDesigner errors and warnings."""

from __future__ import annotations

from typing import Any

from dcc_mcp_touchdesigner.api import skill_entry, skill_error, skill_exception, skill_success
from dcc_mcp_touchdesigner.capability_tiers import build_touchdesigner_host_limited_error
from dcc_mcp_touchdesigner.operations import TouchDesignerHostLimitedError, TouchDesignerOperationError
from dcc_mcp_touchdesigner.operations import inspect_network_errors as _inspect_network_errors


@skill_entry
def main(path: str, max_entries: int = 500) -> dict[str, Any]:
    try:
        return skill_success(
            "TouchDesigner network diagnostics collected.",
            diagnostics=_inspect_network_errors(path, max_entries=max_entries),
        )
    except TouchDesignerHostLimitedError as exc:
        return build_touchdesigner_host_limited_error(
            "inspect_network_errors", reason=exc.reason, message="Network diagnostics are host-limited."
        )
    except TouchDesignerOperationError as exc:
        return skill_error("Network diagnostics failed.", str(exc))
    except Exception as exc:
        return skill_exception(exc, message="Network diagnostics failed.", include_traceback=False)
