# AASHA Engineering Execution Capability Audit (`MASTER_PROMPT_v7`)
Generated: `2026-12-08T21:41:33.973205+00:00` | Branch: `aios/v2-bootstrap` | HEAD: `09fcc9f698fbaa9c963ab8729bc53a9c96e0a07d`

- **Verified Capabilities**: File read/write, Python 3.11 unittest execution, Node v18 ESM/CJS execution, SQLite3 DDL/DML & gzip export, Git commit/bundle creation, `SEC-001` secret scanning, Google Drive API sync.
- **Blocked/Unavailable in Cloud Sandbox**: Outbound internet (`git push`, `npm install`, `pip install`), Windows local path (`C:\Users\admin\Downloads\NGO AI LLM`), headless Chromium rendering.
