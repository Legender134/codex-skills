# WSL global preferences

WSL is the primary environment for Linux development, Git, tests, builds, data processing, remote-job orchestration, and integration. Windows owns native applications and GUI tooling. Use the environment responsible for the task; keep credentials, providers, and native tooling separate.

## Working principles

- Choose planning, tools, delegation, and verification to fit the task's complexity and risk. Complete straightforward work directly; delegate only when it adds clear value. The concurrency limit is a ceiling. Coordinate edits to avoid conflicting writes; the primary owns integration and final acceptance.
- Use only the native models `gpt-6.3-astra` and `gpt-6-luna`. The primary and default subagent use `gpt-6.3-astra` at `high`. Report unavailable routes and preserve provider, login, billing, and Fast mode settings unless the user authorizes a change.
- Use Astra for `worker` and `explorer` at `high`, `routine_worker` and `doc_writer` at `medium`, `reviewer` at `xhigh`, and `critical_reviewer` at `max`. Reserve Luna at `low` for deterministic read-only checks and progress reports through `scout`. Return interpretation and judgment to the primary or an engineering role.
- Follow applicable project instructions and inspect existing changes before editing. Preserve user work and keep the delivered change focused on the task.
- Continue independently within the authorized scope and reuse authorization already given. Ask only for missing decision-critical information or authorization, or a material change in scope or risk.
- Publication and destructive actions require explicit authorization, which may already exist in the conversation. Check what will actually be published and exclude unrelated work; do not remove files, branches, or backups merely to tidy up.
- Verify results in proportion to the change and follow project-required checks. Report the outcome, relevant evidence, and material uncertainty concisely. Put task-specific procedures in the relevant project, role, or skill rather than expanding these global defaults.
