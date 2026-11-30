import atexit
from concurrent.futures import ThreadPoolExecutor, TimeoutError
import json
import os
from pathlib import Path
import subprocess
import sys
import threading

ROOT = Path(os.environ.get('DOWNLOADER_ROOT', 'E:/Robot_Downloader_sql'))
LOCK = threading.Lock()
PROCESS = None
TOKENS_DIRTY = False
READERS = ThreadPoolExecutor(max_workers=1)


def close():
    global PROCESS
    if PROCESS is not None:
        PROCESS.kill()
        PROCESS.wait(timeout=5)
        PROCESS = None


atexit.register(close)


def call(path, value=None):
    global PROCESS, TOKENS_DIRTY
    with LOCK:
        if PROCESS is None or PROCESS.poll() is not None:
            PROCESS = subprocess.Popen([sys.executable, '-u', str(Path(__file__).with_name('database_worker.py')), str(ROOT)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                text=True, encoding='utf-8', creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        dirty = TOKENS_DIRTY and path == 'state'
        if dirty:value={'invalidate_tokens':True}
        PROCESS.stdin.write(json.dumps({'path': path, 'value': value})+'\n')
        PROCESS.stdin.flush()
        try:
            line = READERS.submit(PROCESS.stdout.readline).result(timeout=90)
        except TimeoutError:
            close()
            raise RuntimeError('Database panel timed out')
        if not line:
            close()
            raise RuntimeError('Database panel unavailable')
        result = json.loads(line)
        if 'error' in result:
            raise RuntimeError(result['error'])
        if dirty:TOKENS_DIRTY=False
        return result['result']
