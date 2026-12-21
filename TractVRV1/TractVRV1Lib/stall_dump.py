import sys
import threading
import time
import traceback

STALL_MARK = "Timeout ("
POLL_S = 0.5


class StallDumper:
    def __init__(self, file, after, poll=POLL_S, clock=time.monotonic):
        self.file = file
        self.after = after
        self.poll = poll
        self.clock = clock
        self.lastBeat = clock()
        self.lastDump = float("-inf")
        self._stop = threading.Event()
        self._thread = None

    def beat(self):
        self.lastBeat = self.clock()

    def due(self, now):
        return now - self.lastBeat >= self.after and now - self.lastDump >= self.after

    def start(self):
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name="TractVR stall dump", daemon=True)
            self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None

    def _run(self):
        while not self._stop.wait(self.poll):
            now = self.clock()
            if self.due(now):
                self.dump(now)

    def dump(self, now):
        stalled = now - self.lastBeat
        names = {thread.ident: thread.name for thread in threading.enumerate()}
        lines = [f"{STALL_MARK}{time.strftime('%H:%M:%S')}, main thread silent for {stalled:.0f} s)!\n"]
        own = threading.get_ident()
        for ident, frame in sys._current_frames().items():
            if ident == own:
                continue
            lines.append(f"\nThread 0x{ident:x} {names.get(ident, '')} (most recent call last):\n")
            lines.extend(traceback.format_stack(frame))
        self.file.write("".join(lines) + "\n")
        self.file.flush()
        self.lastDump = now
