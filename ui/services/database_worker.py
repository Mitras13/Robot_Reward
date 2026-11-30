"""Isolated bridge to the existing downloader panel; no listening network port."""
import contextlib
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    root = Path(sys.argv[1]).resolve()
    os.chdir(root)
    sys.path.insert(0, str(root))
    output = sys.stdout
    with contextlib.redirect_stdout(sys.stderr):
        from panel import server
    for line in sys.stdin:
        try:
            body = json.loads(line)
            path = body['path']
            with contextlib.redirect_stdout(sys.stderr):
                if path == 'state':
                    if isinstance(body.get('value'),dict) and body['value'].get('invalidate_tokens'):
                        server.CACHE=(0,None)
                        server.TOKEN_PROBES.clear()
                    result = server.snapshot()
                else:
                    with server.MUTEX:
                        if path == 'settings':
                            server.save_settings(body['value'], {s.label for s in server.specs().DOWNLOADERS})
                        elif path == 'tokens/check':
                            server.probe_tokens()
                        elif path == 'run':
                            spec = server.specs()
                            if (server.CHILD and server.CHILD.poll() is None) or (spec.LOCK_PATH.exists() and spec._lock_owner_alive()):
                                raise ValueError('Robot already running')
                            server.CHILD = subprocess.Popen([sys.executable, str(root/'main.py')], cwd=root,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                        else:
                            raise ValueError('Unknown operation')
                        server.CACHE = (0, None)
                    result = {'ok': True}
            output.write(json.dumps({'result': result}, ensure_ascii=True)+'\n')
        except Exception as exc:
            output.write(json.dumps({'error': str(exc)[:350]})+'\n')
        output.flush()


if __name__ == '__main__':
    main()
