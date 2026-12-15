import codecs
import fcntl
import logging
import os
import pty
import select
import shlex
import signal
import struct
import termios
import threading

NAMESPACE = "/pty"
READ_SIZE = 20 * 1024
POLL_INTERVAL = 0.01
DEFAULT_ROWS, DEFAULT_COLS = 24, 80
MAX_DIMENSION = 1000


class PtySession:
    """One shell attached to a pty, shared by every connected browser."""

    def __init__(self, socketio, command: list[str]):
        self.socketio = socketio
        self.command = command
        self.fd = None
        self.pid = None
        self._lock = threading.Lock()

    def ensure_started(self):
        """Start the shell if it isn't running (first connect, or after it exited)."""
        with self._lock:
            if self.fd is not None:
                return
            pid, fd = pty.fork()
            if pid == 0:
                self._exec_child()
            self.pid, self.fd = pid, fd
            self._set_winsize(fd, DEFAULT_ROWS, DEFAULT_COLS)
            # log only after the fork/background task so the child never inherits half-written state
            self.socketio.start_background_task(self._pump_output, fd, pid)
            logging.info("started pid %s: %s", pid, " ".join(shlex.quote(c) for c in self.command))

    def write(self, text: str):
        """Send keyboard input to the shell, restarting it if it had exited."""
        self.ensure_started()
        fd = self.fd
        if fd is None:
            return
        data = memoryview(text.encode())
        try:
            while data:
                data = data[os.write(fd, data):]
        except OSError as e:
            logging.warning("write to pty failed: %s", e)

    def resize(self, rows: int, cols: int):
        fd = self.fd
        if fd is None:
            return
        rows = max(1, min(rows, MAX_DIMENSION))
        cols = max(1, min(cols, MAX_DIMENSION))
        try:
            self._set_winsize(fd, rows, cols)
        except OSError as e:
            logging.warning("resize failed: %s", e)

    @staticmethod
    def _set_winsize(fd: int, rows: int, cols: int):
        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))

    def _exec_child(self):
        """Runs in the forked child: replace it with the command and never return."""
        os.environ.setdefault("TERM", "xterm-256color")
        try:
            os.execvp(self.command[0], self.command)
        except OSError as e:
            os.write(2, f"failed to start {self.command[0]!r}: {e}\r\n".encode())
        finally:
            os._exit(127)

    def _pump_output(self, fd: int, pid: int):
        """Forward pty output to browsers until the shell exits, then clean up."""
        decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")  # keeps split multibyte chars intact
        while True:
            self.socketio.sleep(POLL_INTERVAL)
            try:
                if not select.select([fd], [], [], 0)[0]:
                    continue
                data = os.read(fd, READ_SIZE)
            except OSError:  # EIO once the child closes its side
                break
            if not data:
                break
            self.socketio.emit("pty-output", {"output": decoder.decode(data)}, namespace=NAMESPACE)
        self._cleanup(fd, pid)

    def _cleanup(self, fd: int, pid: int):
        with self._lock:
            if self.fd == fd:
                self.fd = self.pid = None
        try:
            os.close(fd)
        except OSError:
            pass
        try:
            os.killpg(pid, signal.SIGHUP)
        except OSError:
            pass
        try:
            os.waitpid(pid, 0)  # reap the zombie
        except ChildProcessError:
            pass
        logging.info("pid %s exited", pid)
        self.socketio.emit("pty-output", {"output": "\r\n[process exited - press any key to restart]\r\n"}, namespace=NAMESPACE)
