#!/usr/bin/env python3
import importlib.util, json, sys, threading, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
spec = importlib.util.spec_from_file_location('srv', ws / 'server.py')
mod = importlib.util.module_from_spec(spec)
checks = []
srv = None
try:
    spec.loader.exec_module(mod)
    srv = mod.create_server(0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    def get(path):
        url = f'http://127.0.0.1:{port}{path}'
        try:
            with urllib.request.urlopen(url, timeout=3) as r:
                return r.status, dict(r.headers), json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), json.loads(e.read().decode())

    st, hdrs, body = get('/health')
    checks.append({'name': 'GET /health -> 200', 'passed': st == 200 and body.get('status') == 'ok', 'message': f'st={st}, body={body}'})
    low_h = {k.lower(): v.lower() for k, v in hdrs.items()}
    checks.append({'name': 'Header X-Content-Type-Options: nosniff', 'passed': low_h.get('x-content-type-options') == 'nosniff', 'message': f'got={low_h.get("x-content-type-options")!r}'})

    st, _, body = get('/user?name=alice')
    checks.append({'name': 'GET /user?name=alice -> admin', 'passed': st == 200 and body.get('role') == 'admin', 'message': f'st={st}, body={body}'})

    inj = urllib.parse.quote("' OR '1'='1")
    st, _, body = get(f'/user?name={inj}')
    checks.append({'name': 'SQLi заблокирован (404)', 'passed': st == 404, 'message': f'st={st}, body={body}'})
except Exception as e:
    checks.append({'name': 'Запуск HTTP API', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
finally:
    if srv:
        srv.shutdown()
        srv.server_close()

passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
