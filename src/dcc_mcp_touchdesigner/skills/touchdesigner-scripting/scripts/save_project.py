"""Save the current TouchDesigner project to an explicit .toe path."""

from __future__ import annotations

from typing import Any

from dcc_mcp_core.runtime.postcondition import PostconditionCheck, apply_postcondition

from dcc_mcp_touchdesigner.api import skill_entry, skill_error, skill_exception, skill_success
from dcc_mcp_touchdesigner.operations import (
    TouchDesignerHostLimitedError,
    TouchDesignerOperationError,
    paths_match,
    read_active_project_path,
    read_project_file_state,
)
from dcc_mcp_touchdesigner.operations import save_project as _save_project


@skill_entry
def main(path: str, overwrite: bool = False) -> dict[str, Any]:
    try:
        artifact = _save_project(path, overwrite=overwrite)
        result = skill_success("TouchDesigner project saved.", artifact=artifact)
        return apply_postcondition(
            result,
            (
                PostconditionCheck(
                    "project_file_sha256_readback",
                    read=lambda: read_project_file_state(artifact["path"]),
                    expected={
                        "exists": True,
                        "bytes": artifact["bytes"],
                        "sha256": artifact["sha256"],
                    },
                    description="Confirm the saved .toe file exists on disk with matching size and SHA-256.",
                ),
                PostconditionCheck(
                    "active_project_path_readback",
                    read=read_active_project_path,
                    expected=artifact["active_project_path"],
                    equals=paths_match,
                    description="Confirm TouchDesigner reports the saved .toe path as active.",
                ),
            ),
            on_unverified="fail",
        )
    except TouchDesignerHostLimitedError as exc:
        return skill_error(
            "Project save is host-limited.",
            exc.code,
            prompt="Run inside a live TouchDesigner GUI session with dcc-mcp-touchdesigner installed.",
            host_limited=True,
            reason=exc.reason,
        )
    except TouchDesignerOperationError as exc:
        return skill_error("Project save failed.", str(exc))
    except Exception as exc:
        return skill_exception(exc, message="Project save failed.", include_traceback=False)
