---
name: touchdesigner-scripting
description: "Inspect and author TouchDesigner operator graphs through typed, main-thread-safe tools"
metadata:
  dcc-mcp:
    dcc: touchdesigner
    layer: authoring
    version: "0.1.8" # x-release-please-version
    tags: [touchdesigner, scripting, project, operator, node-graph]
    search-hint: "TouchDesigner inspect create connect operator TOP parameter save project capture"
    tools: tools.yaml
---

# TouchDesigner Scripting

Use these 22 bounded tools to inspect, author, connect, validate, save, open,
and capture a live TouchDesigner project. Every tool declares `affinity: main`;
never access TouchDesigner operators from a background thread.

## Recommended workflow

1. Call `get_project_info` and `list_operators` before editing.
2. Use `inspect_operator`, `inspect_connections`, and `get_op_parameters` to
   capture the exact pre-mutation state.
3. Use `inspect_network_errors` after graph changes to collect bounded
   recursive errors and warnings with node paths. `scriptOP` callback
   exceptions are a host boundary and are not guaranteed to appear in these
   streams. Use `profile_cook_times` to rank bounded `cookTime` and
   `childrenCookTime` hotspots below a component.
4. Use `create_operator` with documented type names such as `noiseTOP` and
   `levelTOP`; wire them with `connect_operators`.
5. Use `set_op_parameter`, `pulse_op_parameter`, `set_operator_flags`,
   `set_operator_layout`, or `disconnect_operator_input` for one explicitly
   addressed mutation.
6. Read/write arbitrary Unicode Text/Table DAT content without a language
   allowlist, using SHA-256 optimistic concurrency, and control root time
   through the typed timeline tools.
7. Export a representative TOP with `capture_top`, save the project with
   `save_project`, and reopen an allowed `.toe` project with `open_project`.
   Key mutating and delivery tools (`save_project`, `open_project`,
   `create_operator`, `set_op_parameter`) verify post-condition readback via
   `dcc_mcp_core.runtime.postcondition` and return `postcondition_unverified`
   instead of silent success on mismatch.
8. Use `delete_operator` only for explicitly named non-root nodes.

## Safety

- `save_project` and `capture_top` reject existing files unless `overwrite` is
  explicitly true.
- `open_project` only accepts absolute `.toe` paths inside
  `DCC_MCP_TOUCHDESIGNER_ALLOWED_PROJECT_ROOTS` (falling back to the active
  project folder when configured); traversal and out-of-bounds paths are
  rejected before loading. Pre-load size and SHA-256 inspection read from one
  opened regular-file descriptor (walking with `dir_fd` / `O_NOFOLLOW` where
  supported). Because TouchDesigner's `project.load()` accepts only a path
  string, restrict write access on allowed project directories to trusted
  principals. Hosts without a live `td` runtime or callable
  `project.load()` / `project.save()` report `host_limited`.
- `/` cannot be deleted.
- Recursive graph, parameter, connector, JSON, and DAT results have explicit
  size/count limits.
- DAT mutation is restricted to Text DAT and Table DAT; executable DAT types
  are rejected.
- DAT text is opaque Unicode data: never detect a language, normalize content,
  or assume LTR layout. TouchDesigner still owns identifier naming rules.
- The public tool catalog exposes no arbitrary Python, expression evaluator,
  or script execution escape hatch.
