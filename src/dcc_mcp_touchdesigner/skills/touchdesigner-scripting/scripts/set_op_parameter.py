"""Set a parameter value on an operator.

Args:
    path: Path to the operator (e.g. '/project1/constant1').
    parameter: Parameter name to set.
    value: Value to set. Type depends on the parameter.

Returns:
    dict confirming the set operation.
"""

from __future__ import annotations

from typing import Any

from dcc_mcp_core.runtime.postcondition import PostconditionCheck, apply_postcondition

from dcc_mcp_touchdesigner.api import skill_entry, skill_error, skill_exception, skill_success
from dcc_mcp_touchdesigner.capability_tiers import build_touchdesigner_host_limited_error
from dcc_mcp_touchdesigner.operations import (
    TouchDesignerHostLimitedError,
    TouchDesignerOperationError,
    expected_operator_parameter_value,
    parameter_values_match,
    read_operator_parameter_value,
    set_operator_parameter,
)


@skill_entry
def main(path: str, parameter: str, value: Any) -> dict[str, Any]:
    try:
        update = set_operator_parameter(path, parameter, value)
        expected = expected_operator_parameter_value(update["operator"]["path"], update["parameter"], value)
        result = skill_success("TouchDesigner parameter updated.", update=update)
        return apply_postcondition(
            result,
            PostconditionCheck(
                "parameter_value_readback",
                read=lambda: read_operator_parameter_value(update["operator"]["path"], update["parameter"]),
                expected=expected,
                equals=parameter_values_match,
                description="Confirm the evaluated parameter value matches the requested value.",
            ),
            on_unverified="fail",
        )
    except TouchDesignerHostLimitedError as exc:
        return build_touchdesigner_host_limited_error(
            "set_op_parameter", reason=exc.reason, message="Parameter update is host-limited."
        )
    except TouchDesignerOperationError as exc:
        return skill_error("Parameter update failed.", str(exc))
    except Exception as exc:
        return skill_exception(exc, message="Parameter update failed.", include_traceback=False)
