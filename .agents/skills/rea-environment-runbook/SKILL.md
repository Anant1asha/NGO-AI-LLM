---
name: rea-environment-runbook
description: >-
  Operational runbook for installing, troubleshooting, and configuring REA (Reverse Engineer Anything)
  and its native decompiler backends (Ghidra 12.2+, OpenJDK 25+, JADX, WABT, ADB, Apktool, and WSL2 rea-linux)
  with Antigravity and other coding agents.
---

# REA Environment & Analysis Provider Runbook

This skill provides step-by-step procedures for managing REA (`rea-agents@7.x`), resolving Windows/WSL2 runtime discrepancies, and configuring native and optional analysis providers.

## 1. Quick Verification & Doctor Health Check

To verify the live REA MCP server status and tool inventory:

```powershell
$env:REA_MCP_DOCTOR_DEADLINE_MS = "60000"
& "C:\Program Files\nodejs\node.exe" "$env:USERPROFILE\tools\rea-agents\node_modules\rea-agents\scripts\rea.mjs" mcp doctor
```

* A healthy output confirms `healthy: true` with `274/274` tools, `6/6` prompts, and `request-flow: true` (`binary_session`).
* Avoid running `npx --yes rea-agents@latest` from Google Drive (`My Drive`) working directories—Google Drive file locking can stall `npm`/`npx` resolution. Install `rea-agents` on local SSD (`%USERPROFILE%\tools\rea-agents`) and invoke `rea.mjs` directly.

## 2. Node.js Runtime & SQLite Support (Windows)

* REA `7.0.0` specifies `^22.23.4 || ^24.22.1 || >=26.12.1`.
* **Recommended**: Install `OpenJS.NodeJS.LTS` (`v26.14.0+`) via `winget install --id OpenJS.NodeJS.LTS --silent --accept-package-agreements --accept-source-agreements`. Node `24.x`/`26.x` natively satisfies the engine check AND enables `inspect_sqlite_database` (`DatabaseSync.limits`, unavailable on Node `22.x`).
* **Fallback (if stuck on an older patch like `v22.23.0`)**: Preload `patch_node_version.cjs` (`Object.defineProperty(process.versions, 'node', { value: '22.23.4' });`) via `NODE_OPTIONS: "-r <path>"`.

## 3. Native & Optional Windows Providers

### Ghidra 12.2+ & OpenJDK 25+ (Required for `rea-agents@7.0.0`)
1. **Install JDK 25+**:
   ```powershell
   winget install --id Microsoft.OpenJDK.25 --silent --accept-package-agreements --accept-source-agreements
   ```
   Example path: `C:\Program Files\Microsoft\jdk-25.0.5.103-hotspot`.
2. **Download Ghidra 12.2**:
   * Asset URL: `https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_12.2_build/ghidra_12.2_PUBLIC_20261016.zip`
   * Extract to: `%USERPROFILE%\tools\ghidra_12.2_PUBLIC`.

### Optional Windows Providers
* **JADX (`REA_JADX_MCP_JAR`)**: Download `jadx-headless-mcp-0.8.0-all.jar` (verify SHA-256 `4b9a01c23845c123c217840182d2b5f2c26a7ca20dec3d08810b310fc80a2372`).
* **WABT (`REA_WABT_BIN_DIRECTORY`)**: Extract `wabt-1.0.42-windows-x64.tar.gz` (`>=1.0.42 <1.1.0`) and point to its `\bin` directory.
* **ADB (`REA_ADB_PATH`)**: Extract Android `platform-tools-latest-windows.zip` and point to `adb.exe`.
* **Apktool (`REA_APKTOOL_COMMAND`)**: Place `apktool.jar` + `apktool.bat` in `%USERPROFILE%\tools\apktool` and point to `apktool.bat`.
* **IDA Pro / JEB / Kuna**: Require licensed/external installations (`REA_IDA_MCP_CONFIG`, running JEB MCP on `127.0.0.1:8425/mcp`, or `REA_KUNA_COMMAND`).

## 4. Antigravity Registration (`%USERPROFILE%\.gemini\config\mcp_config.json`)

Use local SSD paths and pass provider env vars directly in the `rea` server `env` block:
```json
"rea": {
  "command": "C:\\Program Files\\nodejs\\node.exe",
  "args": ["C:\\Users\\<USER>\\tools\\rea-agents\\node_modules\\rea-agents\\scripts\\rea.mjs", "mcp"],
  "env": {
    "GHIDRA_INSTALL_DIR": "C:\\Users\\<USER>\\tools\\ghidra_12.2_PUBLIC",
    "JAVA_HOME": "C:\\Program Files\\Microsoft\\jdk-25.0.5.103-hotspot",
    "REA_JADX_MCP_JAR": "C:\\Users\\<USER>\\tools\\jadx\\jadx-headless-mcp-0.8.0-all.jar",
    "REA_WABT_BIN_DIRECTORY": "C:\\Users\\<USER>\\tools\\wabt\\wabt-1.0.42\\bin",
    "REA_ADB_PATH": "C:\\Users\\<USER>\\tools\\platform-tools\\adb.exe",
    "REA_APKTOOL_COMMAND": "C:\\Users\\<USER>\\tools\\apktool\\apktool.bat"
  }
}
```

## 5. WSL2 `rea-linux` Dual-Server Setup (Linux-Only Tools)

Tools like `gdb`, `tshark`, `sigrok-cli`, `pwntools`, `wakaru`, `inspect_evm_interface`, and `capture_process_scenario` are Linux-only (`unsupported_host` on `win32`). To enable them on Windows via WSL2 `Ubuntu`:
1. Inside WSL2 `Ubuntu`, install Linux Node.js `26.x` to `/opt/node-v26...` (symlinked to `/usr/local/bin/node`), `rea-agents` to `/opt/rea-agents`, `@wakaru/cli` to `/opt/wakaru`, `gdb`, `tshark`, `sigrok-cli`, `cmake`, `build-essential`, and `pwntools==4.15.0` in `/opt/pwntools-venv` (`cmake` + `build-essential` are required to compile `unicorn` on Python 3.14).
2. Register `"rea-linux"` in `mcp_config.json` using `env` in `args` (avoids `WSLENV` forwarding issues):
   ```json
   "rea-linux": {
     "command": "wsl.exe",
     "args": [
       "-d", "Ubuntu", "--", "env",
       "PATH=/usr/local/bin:/usr/bin:/bin",
       "REA_PWNTOOLS_PYTHON=/opt/pwntools-venv/bin/python",
       "REA_WAKARU_COMMAND=/opt/wakaru/node_modules/.bin/wakaru",
       "REA_TSHARK_COMMAND=/usr/bin/tshark",
       "REA_SIGROK_COMMAND=/usr/bin/sigrok-cli",
       "/usr/local/bin/node",
       "/opt/rea-agents/node_modules/rea-agents/scripts/rea.mjs",
       "mcp"
     ]
   }
   ```

## Unity IL2CPP APK Extraction (Windows Python 3.15 Workaround)
- When `classes.dex` is a thin Unity wrapper or `REA_JADX_MCP_JAR` is unset, extract `global-metadata.dat` and `ScriptingAssemblies.json` and inspect via `inspect_il2cpp_metadata`.
- To unpack `assets/bin/Data/data.unity3d` (`TextAsset`, `Sprite`, `AnimationClip`, `ParticleSystem`) without Python 3.15 wheel/MSVC build errors, use: `uv run --python 3.12 --with UnityPy python -c ...`.
