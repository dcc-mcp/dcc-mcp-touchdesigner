"""Tool-level capability tier declaration and schema consistency tests."""

from __future__ import annotations

import ast
import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from dcc_mcp_core.host.capability_tier import (
    CAPABILITY_TIER_ERROR_CODE,
    CapabilityTier,
    HostContext,
    parse_capability_tier,
)

SKILL_ROOT = Path(__file__).parent.parent / "src" / "dcc_mcp_touchdesigner" / "skills" / "touchdesigner-scripting"


def _load_tools_manifest() -> list[dict]:
    return yaml.safe_load((SKILL_ROOT / "tools.yaml").read_text(encoding="utf-8"))["tools"]


def _load_script_module(source_file: str):
    script_path = SKILL_ROOT / source_file
    spec = importlib.util.spec_from_file_location(f"td_cap_test_{script_path.stem}", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _minimal_arguments(tool: dict) -> dict:
    schema = tool["input_schema"]
    props = schema.get("properties") or {}
    required = schema.get("required") or []
    args: dict = {}
    for name in required:
        prop = props[name]
        if name in {"path", "parent_path", "source_path", "target_path"}:
            args[name] = "/project1/noise1" if tool["name"] not in {"open_project", "save_project"} else "/tmp/demo.toe"
        elif name == "output_path":
            args[name] = "/tmp/out.png"
        elif name == "flags":
            args[name] = {"display": True}
        elif prop.get("type") == "string":
            args[name] = "value"
        elif prop.get("type") == "object":
            args[name] = {}
        else:
            args[name] = 1
    if tool["name"] == "set_operator_layout":
        args["x"] = 10
    elif tool["name"] == "set_timeline_state":
        args["frame"] = 1.0
    return args


def test_capability_tier_enum_and_unknown_tool_default():
    from dcc_mcp_touchdesigner.capability_tiers import (
        HOST_ID,
        touchdesigner_capability_registry,
    )

    assert {tier.value for tier in CapabilityTier} == {"verified", "partial", "host_limited", "untested"}
    for raw in ("verified", "partial", "host_limited", "untested"):
        assert parse_capability_tier(raw).value == raw
    with pytest.raises(ValueError, match="unknown capability tier"):
        parse_capability_tier("bogus")

    registry = touchdesigner_capability_registry()
    unknown = registry.assess("does_not_exist", HostContext(HOST_ID, "2025.33070", "win32"))
    assert unknown.tier is CapabilityTier.UNTESTED
    assert unknown.is_unverified is True

    unknown_headless = registry.assess("does_not_exist", HostContext(HOST_ID, "headless", "linux"))
    assert unknown_headless.tier is CapabilityTier.UNTESTED


def test_all_registered_tools_are_honestly_declared():
    from dcc_mcp_touchdesigner.capability_tiers import (
        HEADLESS_HOST_VERSION,
        HOST_ID,
        REGISTERED_TOOL_NAMES,
        touchdesigner_capability_declarations,
        touchdesigner_capability_registry,
    )

    manifest_names = {tool["name"] for tool in _load_tools_manifest()}
    assert len(manifest_names) == 22
    assert set(REGISTERED_TOOL_NAMES) == manifest_names

    registry = touchdesigner_capability_registry()

    headless_snapshot = touchdesigner_capability_declarations(host_version=HEADLESS_HOST_VERSION, platform="linux")
    assert set(headless_snapshot["tools"]) == manifest_names
    for tool_name, entry in headless_snapshot["tools"].items():
        assert entry["tier"] == CapabilityTier.HOST_LIMITED.value, tool_name
        assert entry["limitation"]
        assert registry.assess(tool_name, HostContext(HOST_ID, HEADLESS_HOST_VERSION, "linux")).is_unverified is True

    live_snapshot = touchdesigner_capability_declarations(host_version="2025.33070", platform="win32")
    assert set(live_snapshot["tools"]) == manifest_names
    for tool_name, entry in live_snapshot["tools"].items():
        assert entry["tier"] == CapabilityTier.UNTESTED.value, tool_name
        assert entry["tier"] != CapabilityTier.VERIFIED.value, tool_name
        assert entry["limitation"]


def test_host_limited_error_payload_preserves_core_and_adapter_contract():
    from dcc_mcp_touchdesigner.capability_tiers import (
        HEADLESS_HOST_VERSION,
        HOST_ID,
        build_touchdesigner_host_limited_error,
    )

    headless_payload = build_touchdesigner_host_limited_error(
        "open_project",
        context=HostContext(HOST_ID, HEADLESS_HOST_VERSION, "linux"),
    )
    assert headless_payload["success"] is False
    assert headless_payload["error"] == CAPABILITY_TIER_ERROR_CODE
    assert headless_payload["context"]["capability_tier"] == CapabilityTier.HOST_LIMITED.value
    assert headless_payload["context"]["tool"] == "open_project"
    assert headless_payload["context"]["host"] == HOST_ID
    assert headless_payload["context"]["limitation"]
    assert headless_payload["context"]["host_limited"] is True
    assert headless_payload["context"]["reason"] == headless_payload["context"]["limitation"]
    assert headless_payload["prompt"]

    runtime_payload = build_touchdesigner_host_limited_error(
        "open_project",
        reason="TouchDesigner host does not expose callable project.load().",
        message="Project open is host-limited.",
        context=HostContext(HOST_ID, "2025.33070", "win32"),
    )
    assert runtime_payload["success"] is False
    assert runtime_payload["error"] == CAPABILITY_TIER_ERROR_CODE
    assert runtime_payload["message"] == "Project open is host-limited."
    assert runtime_payload["context"]["capability_tier"] == CapabilityTier.HOST_LIMITED.value
    assert runtime_payload["context"]["limitation"] == "TouchDesigner host does not expose callable project.load()."
    assert runtime_payload["context"]["host_limited"] is True
    assert runtime_payload["context"]["reason"] == runtime_payload["context"]["limitation"]


def test_get_project_info_exposes_machine_readable_capability_tiers(monkeypatch):
    from dcc_mcp_touchdesigner.operations import get_project_info

    root = SimpleNamespace(path="/", children=[])
    fake_td = SimpleNamespace(
        project=SimpleNamespace(name="demo.toe", cookRate=60.0, realTime=True),
        app=SimpleNamespace(version="099", build="2025.33070", product="TouchDesigner", processId=1234),
        op=lambda path: root if path == "/" else None,
    )
    monkeypatch.setitem(sys.modules, "td", fake_td)

    info = get_project_info()
    declarations = info["capability_tiers"]
    assert declarations["host"] == "touchdesigner"
    assert declarations["host_version"] == "2025.33070"
    assert len(declarations["tools"]) == 22
    assert all(entry["tier"] == CapabilityTier.UNTESTED.value for entry in declarations["tools"].values())


def test_all_scripts_return_host_limited_payload_without_td(monkeypatch, tmp_path):
    monkeypatch.setitem(sys.modules, "td", None)
    monkeypatch.setenv("DCC_MCP_TOUCHDESIGNER_ALLOWED_PROJECT_ROOTS", str(tmp_path))
    toe_path = tmp_path / "demo.toe"
    toe_path.write_bytes(b"toe")

    for tool in _load_tools_manifest():
        module = _load_script_module(tool["source_file"])
        args = _minimal_arguments(tool)
        if tool["name"] == "open_project":
            args["path"] = str(toe_path)
        elif tool["name"] == "save_project":
            args["path"] = str(tmp_path / "out.toe")
        elif tool["name"] == "capture_top":
            args["output_path"] = str(tmp_path / "out.png")

        result = module.main(**args)
        assert result["success"] is False, tool["name"]
        assert result["error"] == CAPABILITY_TIER_ERROR_CODE, tool["name"]
        assert result["context"]["capability_tier"] == CapabilityTier.HOST_LIMITED.value, tool["name"]
        assert result["context"]["limitation"], tool["name"]
        assert result["context"]["host_limited"] is True, tool["name"]
        assert result["context"]["reason"] == result["context"]["limitation"], tool["name"]


def test_tools_yaml_parameters_match_handler_signatures():
    for tool in _load_tools_manifest():
        script_path = SKILL_ROOT / tool["source_file"]
        tree = ast.parse(script_path.read_text(encoding="utf-8"))
        handlers = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main"]
        assert len(handlers) == 1, tool["name"]
        fn = handlers[0]
        handler_params = [arg.arg for arg in fn.args.args] + [arg.arg for arg in fn.args.kwonlyargs]
        schema_params = list((tool["input_schema"].get("properties") or {}).keys())
        assert sorted(handler_params) == sorted(schema_params), (
            f"parameter drift for {tool['name']}: handler={handler_params} schema={schema_params}"
        )
