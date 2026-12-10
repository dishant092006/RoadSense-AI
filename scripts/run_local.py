"""Start and supervise the local API and dashboard from one terminal."""
from contextlib import ExitStack
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parents[1]
HOST = '127.0.0.1'
SERVICES = (
    ('API', 8000, '/health', [
        '-m', 'uvicorn', 'backend.main:app', '--host', HOST, '--port', '8000',
    ]),
    ('Dashboard', 8501, '/_stcore/health', [
        '-m', 'streamlit', 'run', 'app/dashboard.py',
        '--server.address', HOST, '--server.port', '8501',
        '--server.headless', 'true',
    ]),
)


def run():
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    try:
        from src.database import read_warehouse
        from src.prediction.service import champion
        data = read_warehouse()
        _, metadata = champion()
    except Exception as exc:
        print(f'Local setup is not ready: {exc}\nRun .\\setup.bat first.', file=sys.stderr)
        return 1

    for name, port, _, _ in SERVICES:
        try:
            with socket.socket() as probe:
                probe.bind((HOST, port))
        except OSError as exc:
            print(f'{name} cannot use port {port}: {exc}. Stop the existing service and retry.', file=sys.stderr)
            return 1

    print(f'Loaded {len(data)} verified rows; approved model: {metadata["selected_model"]}.', flush=True)
    print('Starting RoadSense AI. Press Ctrl+C to stop both services.', flush=True)
    reports = ROOT / 'reports'
    reports.mkdir(exist_ok=True)
    processes = []
    opener = build_opener(ProxyHandler({}))

    with ExitStack() as stack:
        try:
            for name, port, health_path, args in SERVICES:
                log_path = reports / f'{name.lower()}.log'
                log = stack.enter_context(log_path.open('w', encoding='utf-8'))
                process = subprocess.Popen(
                    [sys.executable, *args], cwd=ROOT,
                    stdout=log, stderr=subprocess.STDOUT,
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == 'nt' else 0,
                )
                processes.append((name, port, health_path, process, log_path))

            pending = {name for name, _, _, _ in SERVICES}
            deadline = time.monotonic() + 90
            while True:
                for name, port, health_path, process, log_path in processes:
                    if process.poll() is not None:
                        details = '\n'.join(log_path.read_text(encoding='utf-8', errors='replace').splitlines()[-20:])
                        raise RuntimeError(f'{name} exited with code {process.returncode}. See {log_path}\n{details}')
                    if name in pending:
                        try:
                            with opener.open(f'http://{HOST}:{port}{health_path}', timeout=2) as response:
                                if response.status == 200:
                                    pending.remove(name)
                        except (URLError, TimeoutError, OSError):
                            pass
                if not pending:
                    break
                if time.monotonic() > deadline:
                    raise RuntimeError(f'Startup timed out for {", ".join(sorted(pending))}. See logs in {reports}.')
                time.sleep(0.5)

            print('\nDashboard: http://localhost:8501\nAPI docs:  http://localhost:8000/docs', flush=True)
            print(f'Logs: {reports / "api.log"} and {reports / "dashboard.log"}\n', flush=True)
            while True:
                for name, _, _, process, log_path in processes:
                    if process.poll() is not None:
                        raise RuntimeError(f'{name} exited with code {process.returncode}. See {log_path}')
                time.sleep(0.5)
        except KeyboardInterrupt:
            print('\nStopping RoadSense AI...', flush=True)
            return 0
        except (OSError, RuntimeError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
        finally:
            for _, _, _, process, _ in processes:
                if process.poll() is None:
                    if os.name == 'nt':
                        # Windows venv launchers can own a second interpreter process.
                        # Stop that entire service tree so its port is released.
                        subprocess.run(
                            ['taskkill', '/PID', str(process.pid), '/T', '/F'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            check=False,
                        )
                    else:
                        process.terminate()
            for _, _, _, process, _ in processes:
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


if __name__ == '__main__':
    raise SystemExit(run())
