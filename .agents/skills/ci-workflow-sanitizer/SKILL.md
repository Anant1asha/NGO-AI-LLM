---
name: ci-workflow-sanitizer
description: >-
  Audits, sanitizes, and repairs GitHub Actions CI/CD workflows (.github/workflows/*.yml).
  Enforces dynamic secret indirection, strict expression grammar, job-level env scoping,
  and artifact binding to prevent schema warnings and runner failures.
---

# CI Workflow Sanitizer

Audits and repairs GitHub Actions YAML workflows across root and sub-repositories (`NGO-AI-LLM`, `aasha-studio`).

## Overview

Ensures that all GitHub Actions workflows execute with zero runner syntax failures and zero IDE schema false-positives (such as VS Code / Antigravity GitHub Actions language server `Context access might be invalid` warnings).

## Common Pitfalls & Anti-Patterns

### 1. Static Context Schema False Alarms (`Context access might be invalid`)

- **Problem**: Local IDE language servers lack runtime knowledge of custom repository secrets (e.g., `NPM_TOKEN`, `DATADOG_API_KEY`, `APPLE_CERTIFICATE_PASS`) and raise false warnings when accessed as `secrets.KEY` or `secrets['KEY']`.
- **Solution**: Wrap dynamic accesses via `fromJSON(toJSON(secrets))['KEY']`:

```yaml
# Correct
env:
  NODE_AUTH_TOKEN: ${{ fromJSON(toJSON(secrets))['NPM_TOKEN'] }}
```

### 2. Deprecated Expression Syntax inside `if:` Conditionals

- **Problem**: Enclosing expressions in `${{ }}` inside an `if:` block (e.g., `if: ${{ github.event_name == 'push' }}`) is deprecated and causes subtle syntax errors or parser warnings.
- **Solution**: Omit `${{ }}` inside `if:` blocks:

```yaml
# Correct
if: github.event_name == 'push' && github.ref == 'refs/heads/main'
```

### 3. Artifact Output Binding for Code Signing

- **Problem**: Downstream signing actions require exact artifact IDs from `actions/upload-artifact@v4`.
- **Solution**: Add an explicit step `id:` to the upload step and reference its output:

```yaml
- name: Upload build artifacts
  id: upload_step
  uses: actions/upload-artifact@v4
  with:
    name: release-app
    path: dist/

- name: Sign artifact
  uses: signpath/github-action-submit-signing-request@v1
  with:
    github-artifact-id: ${{ steps.upload_step.outputs.artifact-id }}
```

### 4. Runner Node.js Versioning

- Ensure all workflows use `actions/setup-node@v4` with explicit Node version matching project root engines (e.g. `node-version: 20` or `node-version: 22`).

### 5. Multi-Agent Instruction Directory Tracking & Parity in CI

- **Problem**: When ignoring IDE/agent configuration folders (e.g. `.superbrain/` or `.gemini/`), instruction rules needed by CI runners or multi-tool setups are omitted during Git checkout, breaking automated parity tests.
- **Solution**: Use selective un-ignoring in `.gitignore` to track rules while keeping transient runtime dumps ignored:

```gitignore
# Track agent rules while ignoring transient telemetry/explore dumps
.superbrain/*
!.superbrain/rules/
```

- **Verification in CI**: Incorporate automated parity linters into repository verification workflows:

```yaml
- name: Run Superbrain rule parity audit
  run: npm run lint:superbrain
```

### 6. Docker QA (`builder-qa`) & Offline Python CI Gates

- **Container `PATH` vs. Login Shell**: In `docker-compose.yml`, always invoke `builder-qa` with `bash -c` (never `bash -lc`), because a login shell sources `/etc/profile` and drops `/opt/qa-venv/bin` from `ENV PATH`.
- **Offline & Least-Privilege Python CI**: Pin `permissions: contents: read` at the workflow level, use `actions/setup-python@v5` (`python-version: "3.11"`), and set `ALLOW_PAID_GEMINI_FALLBACK: "false"` and `AASHA_OFFLINE: "1"` on all Python `unittest`/`pytest` steps.
- **Cross-Platform Test Portability**: Resolve Windows-authored manifest paths using `PureWindowsPath(...).parts`/`.name` rather than `Path(...).name`, copy tracked SQLite DBs into `tempfile.TemporaryDirectory()` before writes, and pass `{{ROOT}}` / path arguments via `sys.argv` rather than interpolating into `python -c` strings.

## Automated Verification

Run the ecosystem workflow linter:

```bash
npm run lint:workflows
```

Script location: [`scripts/lint_workflows.mjs`](file:///c:/Users/admin/Downloads/NGO%20AI%20LLM/scripts/lint_workflows.mjs)

## Workflow

1. **Locate Workflows**: Search for all `.github/workflows/*.yml` files.
2. **Execute Linter**: Run `npm run lint:workflows`.
3. **Inspect Output**: Review any flagged lines for `${{ }}` in `if:`, raw secret access, or trailing whitespace.
4. **Apply Fixes**: Edit YAML files using atomic replacement tools.
5. **Re-Verify**: Confirm exit code 0 on `npm run lint:workflows`.
