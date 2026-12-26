"""Create a typed operator inside a TouchDesigner component."""

from __future__ import annotations

from typing import Any, Optional

from dcc_mcp_core.runtime.postcondition import PostconditionCheck, apply_postcondition

from dcc_mcp_touchdesigner.api import skill_entry, skill_error, skill_exception, skill_success
from dcc_mcp_touchdesigner.capability_tiers import build_touchdesigner_host_limited_error
from dcc_mcp_touchdesigner.operations import (
    TouchDesignerHostLimitedError,
    TouchDesignerOperationError,
    read_operator_identity,
)
from dcc_mcp_touchdesigner.operations import create_operator as _create_operator


@skill_entry
def main(parent_path: str, operator_type: str, name: Optional[str] = None) -> dict[str, Any]:
    try:
        created = _create_operator(parent_path, operator_type, name=name)
        operator = created["operator"]
        result = skill_success("TouchDesigner operator created.", created=created)
        return apply_postcondition(
            result,
            PostconditionCheck(
                "operator_exists_readback",
                read=lambda: read_operator_identity(operator["path"]),
                expected={"path": operator["path"], "type": operator["type"]},
                description="Confirm the created operator resolves with the expected path and type.",
            ),
            on_unverified="fail",
        )
    except TouchDesignerHostLimitedError as exc:
        return build_touchdesigner_host_limited_error(
            "create_operator", reason=exc.reason, message="Operator creation is host-limited."
        )
    except TouchDesignerOperationError as exc:
        return skill_error("Operator creation failed.", str(exc))
    except Exception as exc:
        return skill_exception(exc, message="Operator creation failed.", include_traceback=False)
