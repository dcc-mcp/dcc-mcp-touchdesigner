"""Open an existing TouchDesigner .toe project within allowed directories."""

from __future__ import annotations

from typing import Any

from dcc_mcp_core.runtime.postcondition import PostconditionCheck, apply_postcondition

from dcc_mcp_touchdesigner.api import skill_entry, skill_error, skill_exception, skill_success
from dcc_mcp_touchdesigner.operations import (
    TouchDesignerHostLimitedError,
    TouchDesignerOperationError,
    paths_match,
    read_active_project_path,
    read_root_operator_count,
)
from dcc_mcp_touchdesigner.operations import open_project as _open_project


@skill_entry
def main(path: str) -> dict[str, Any]:
    try:
        project = _open_project(path)
        result = skill_success("TouchDesigner project opened.", project=project)
        return apply_postcondition(
            result,
            (
                PostconditionCheck(
                    "active_project_path_readback",
                    read=read_active_project_path,
                    expected=project["path"],
                    equals=paths_match,
                    description="Confirm TouchDesigner reports the requested .toe project as active.",
                ),
                PostconditionCheck(
                    "root_operator_count_readback",
                    read=read_root_operator_count,
                    expected=project["root_operator_count"],
                    equals=lambda actual, expected: type(actual) is int and actual == expected,
                    description="Confirm root operator count matches the post-load readback summary.",
                ),
            ),
            on_unverified="fail",
        )
    except TouchDesignerHostLimitedError as exc:
        return skill_error(
            "Project open is host-limited.",
            exc.code,
            prompt="Run inside a live TouchDesigner GUI session with dcc-mcp-touchdesigner installed.",
            host_limited=True,
            reason=exc.reason,
        )
    except TouchDesignerOperationError as exc:
        return skill_error("Project open failed.", str(exc))
    except Exception as exc:
        return skill_exception(exc, message="Project open failed.", include_traceback=False)
