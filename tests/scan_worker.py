import atexit
import json
import locale
import os
from pathlib import Path
import runpy
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import traceback


_worker = None
_lock = threading.Lock()


class ScanWorker:
    def __init__(self, python, pythonpath):
        self.directory = tempfile.TemporaryDirectory(prefix="stay-safe-scan-")
        self.path = Path(self.directory.name)
        self.connection, peer = socket.socketpair()
        try:
            with peer:
                self.process = subprocess.Popen(
                    [python, "-B", str(Path(__file__).resolve()), str(peer.fileno())],
                    cwd=self.path, env={"HOME": self.directory.name, "PYTHONPATH": pythonpath},
                    pass_fds=(peer.fileno(),), start_new_session=True, stdout=subprocess.DEVNULL,
                )
        except BaseException:
            self.connection.close()
            self.directory.cleanup()
            raise
        self.replies = self.connection.makefile("rb")
        self.encoding = locale.getpreferredencoding(False)

    def close(self):
        from tests.support import hang_guard

        self.replies.close()
        self.connection.close()
        try:
            self.process.wait(timeout=hang_guard(1))
        except subprocess.TimeoutExpired:
            self.kill()
        self.directory.cleanup()

    def kill(self):
        try:
            os.killpg(self.process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        self.process.wait()

    def output(self, name):
        return (self.path / name).read_text(encoding=self.encoding)

    def scan(self, command, cwd, environment, timeout):
        environment = {key: os.fsdecode(value) for key, value in environment.items()}
        (self.path / "request").write_text(
            json.dumps([list(map(os.fsdecode, command[4:])), str(Path.cwd() / cwd), environment]),
            encoding="utf-8",
        )
        for name in ("stdout", "stderr"):
            (self.path / name).write_bytes(b"")
        self.connection.settimeout(timeout)
        try:
            self.connection.sendall(b"\n")
            reply = self.replies.readline(16)
        except socket.timeout:
            self.kill()
            raise subprocess.TimeoutExpired(
                command, timeout, output=(self.path / "stdout").read_bytes(), stderr=(self.path / "stderr").read_bytes(),
            ) from None
        if not reply.endswith(b"\n"):
            self.kill()
            raise RuntimeError("Scanner worker exited without returning a process status")
        return subprocess.CompletedProcess(command, int(reply), self.output("stdout"), self.output("stderr"))


def close_worker():
    global _worker
    if _worker is not None:
        _worker.close()
        _worker = None


def scan(command, cwd, environment, timeout):
    global _worker
    with _lock:
        if _worker is None:
            _worker = ScanWorker(command[0], environment["PYTHONPATH"])
        try:
            return _worker.scan(command, Path(cwd), environment, timeout)
        except BaseException:
            close_worker()
            raise


def run_scan(args, cwd, environment, stdout, stderr):
    os.dup2(stdout.fileno(), 1)
    os.dup2(stderr.fileno(), 2)
    if "LC_CTYPE" in os.environ:
        environment["LC_CTYPE"] = os.environ["LC_CTYPE"]
    os.environ.clear()
    os.environ.update(environment)
    os.chdir(cwd)
    sys.path[0] = os.getcwd()
    from stay_safe import chalkbadger_data

    chalkbadger_data.FILENAME = environment["STAY_SAFE_TEST_BUNDLE"]
    sys.argv = ["stay_safe", *args]
    try:
        runpy.run_module("stay_safe", run_name="__main__", alter_sys=True)
    except SystemExit as stopped:
        if stopped.code is None:
            return 0
        if isinstance(stopped.code, int):
            return stopped.code
        print(stopped.code, file=sys.stderr)
        return 1
    return 0


def serve(socket_fd):
    import stay_safe.cli
    import unittest.mock

    directory = Path.cwd()
    with socket.socket(fileno=socket_fd) as connection, connection.makefile("rb") as requests:
        for _ in requests:
            args, cwd, environment = json.loads((directory / "request").read_text(encoding="utf-8"))
            with (directory / "stdout").open("wb") as stdout, (directory / "stderr").open("wb") as stderr:
                pid = os.fork()
                if pid == 0:
                    requests.close()
                    connection.close()
                    try:
                        status = run_scan(args, cwd, environment, stdout, stderr)
                    except BaseException:
                        traceback.print_exc()
                        status = 1
                    finally:
                        sys.stdout.flush()
                        sys.stderr.flush()
                        os._exit(status & 255)
            _, status = os.waitpid(pid, 0)
            connection.sendall(f"{os.waitstatus_to_exitcode(status)}\n".encode("ascii"))


if __name__ == "__main__":
    serve(int(sys.argv[1]))
else:
    atexit.register(close_worker)
