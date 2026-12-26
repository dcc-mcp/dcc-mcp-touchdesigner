"""Profile bounded TouchDesigner Cook-time hotspots."""

from __future__ import annotations

from typing import Any

from dcc_mcp_touchdesigner.api import skill_entry, skill_error, skill_exception, skill_success
from dcc_mcp_touchdesigner.capability_tiers import build_touchdesigner_host_limited_error
from dcc_mcp_touchdesigner.operations import TouchDesignerHostLimitedError, TouchDesignerOperationError
from dcc_mcp_touchdesigner.operations import profile_cook_times as _profile_cook_times


@skill_entry
def main(path: str, top_n: int = 10, max_nodes: int = 5000) -> dict[str, Any]:
    try:
        return skill_success(
            "TouchDesigner Cook-time hotspots collected.",
            profile=_profile_cook_times(path, top_n=top_n, max_nodes=max_nodes),
        )
    except TouchDesignerHostLimitedError as exc:
        return build_touchdesigner_host_limited_error(
            "profile_cook_times", reason=exc.reason, message="Cook-time profiling is host-limited."
        )
    except TouchDesignerOperationError as exc:
        return skill_error("Cook-time profiling failed.", str(exc))
    except Exception as exc:
        return skill_exception(exc, message="Cook-time profiling failed.", include_traceback=False)
