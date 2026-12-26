"""Pulse one explicit TouchDesigner parameter."""

from __future__ import annotations

from typing import Any

from dcc_mcp_touchdesigner.api import skill_entry, skill_error, skill_exception, skill_success
from dcc_mcp_touchdesigner.capability_tiers import build_touchdesigner_host_limited_error
from dcc_mcp_touchdesigner.operations import (
    TouchDesignerHostLimitedError,
    TouchDesignerOperationError,
    pulse_operator_parameter,
)


@skill_entry
def main(
    path: str,
    parameter: str,
    value: Any = 1,
    frames: int = 0,
    seconds: float = 0.0,
) -> dict[str, Any]:
    try:
        pulse = pulse_operator_parameter(path, parameter, value=value, frames=frames, seconds=seconds)
        return skill_success("TouchDesigner parameter pulsed.", pulse=pulse)
    except TouchDesignerHostLimitedError as exc:
        return build_touchdesigner_host_limited_error(
            "pulse_op_parameter", reason=exc.reason, message="Parameter pulse is host-limited."
        )
    except TouchDesignerOperationError as exc:
        return skill_error("Parameter pulse failed.", str(exc))
    except Exception as exc:
        return skill_exception(exc, message="Parameter pulse failed.", include_traceback=False)
