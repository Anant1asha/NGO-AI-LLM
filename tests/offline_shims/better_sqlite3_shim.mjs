import { execFileSync } from 'node:child_process';
import { resolvePythonBin } from '../../scripts/lib/python_bin.mjs';

let NativeDatabaseSync = null;
try {
  ({ DatabaseSync: NativeDatabaseSync } = await import('node:sqlite'));
} catch {
  NativeDatabaseSync = null;
}

const pythonBin = resolvePythonBin();

const PY_BRIDGE = `
import json, sqlite3, sys
req = json.loads(sys.stdin.read())
db = sqlite3.connect(req['db_path'])
db.row_factory = sqlite3.Row
op = req['op']
if op == 'exec':
    db.executescript(req['sql'])
    db.commit()
    print(json.dumps({'ok': True}))
elif op in ('run', 'get', 'all'):
    cur = db.execute(req['sql'], req.get('params', []))
    if op == 'run':
        db.commit()
        print(json.dumps({'changes': cur.rowcount, 'lastInsertRowid': cur.lastrowid}))
    elif op == 'get':
        row = cur.fetchone()
        print(json.dumps(dict(row) if row is not None else None))
    else:
        rows = cur.fetchall()
        print(json.dumps([dict(r) for r in rows]))
`;

function callSqlite(dbPath, op, sql, params = []) {
  const out = execFileSync(pythonBin, ['-c', PY_BRIDGE], {
    input: JSON.stringify({ db_path: dbPath, op, sql, params }),
    encoding: 'utf8',
    maxBuffer: 10 * 1024 * 1024,
    stdio: ['pipe', 'pipe', 'pipe'],
  });
  return JSON.parse(out);
}

function normalizeParams(params) {
  return params.map((p) => {
    if (p === undefined) return null;
    if (typeof p === 'boolean') return p ? 1 : 0;
    return p;
  });
}

export default class Database {
  constructor(dbPath) {
    this.dbPath = dbPath;
    this._txDepth = 0;
    this._native = NativeDatabaseSync ? new NativeDatabaseSync(dbPath) : null;
  }
  pragma(stmt) {
    if (this._native) {
      this._native.exec(`PRAGMA ${stmt};`);
      return;
    }
    callSqlite(this.dbPath, 'exec', `PRAGMA ${stmt};`);
  }
  exec(sql) {
    if (this._native) {
      this._native.exec(sql);
      return;
    }
    callSqlite(this.dbPath, 'exec', sql);
  }
  prepare(sql) {
    if (this._native) {
      const stmt = this._native.prepare(sql);
      return {
        run(...params) { return stmt.run(...normalizeParams(params)); },
        get(...params) { return stmt.get(...normalizeParams(params)); },
        all(...params) { return stmt.all(...normalizeParams(params)); },
      };
    }
    const dbPath = this.dbPath;
    return {
      run(...params) { return callSqlite(dbPath, 'run', sql, params); },
      get(...params) { return callSqlite(dbPath, 'get', sql, params); },
      all(...params) { return callSqlite(dbPath, 'all', sql, params); }
    };
  }
  transaction(fn) {
    const self = this;
    const runner = (...args) => {
      if (!self._native) return fn(...args);
      const isOuter = self._txDepth === 0;
      self._txDepth += 1;
      if (isOuter) self._native.exec('BEGIN');
      try {
        const res = fn(...args);
        if (isOuter) self._native.exec('COMMIT');
        return res;
      } catch (err) {
        if (isOuter) {
          try { self._native.exec('ROLLBACK'); } catch {}
        }
        throw err;
      } finally {
        self._txDepth -= 1;
      }
    };
    runner.immediate = runner;
    runner.deferred = runner;
    runner.exclusive = runner;
    return runner;
  }
  close() {
    if (this._native) {
      this._native.close();
      this._native = null;
    }
  }
}
