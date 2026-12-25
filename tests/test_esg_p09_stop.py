"""P09-R01: the processes of their own stop when they are told to, and leave nothing half done when they are killed. Real processes."""
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from esg_harness import TEST_DB  # noqa: E402
import test_esg_p09_watch as w  # noqa: E402
from esg_rag import meter_watch as watch, notice_sink  # noqa: E402
from esg_rag.meter_tables import Incident, MeterWatchRun, Notice  # noqa: E402
from esg_rag.stopping import Stop  # noqa: E402

INFERENCE = Path(__file__).resolve().parents[1] / "inference"


def start(code, **env):
    return subprocess.Popen([sys.executable, "-W", "ignore", *code], cwd=INFERENCE, env={**os.environ, **env}, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)


class Stopping(unittest.TestCase):
    def test_a_signal_at_any_moment_never_blocks_the_process(self):
        """threading.Event.set() inside a handler waits for a lock of the interrupted thread; this program then never ended."""
        storm = ("import signal, time\nfrom esg_rag.stopping import Stop\ns = Stop()\nsignal.signal(signal.SIGALRM, lambda *_: s.set())\n"
                 "signal.setitimer(signal.ITIMER_REAL, .0003, .0003)\nend = time.monotonic() + 1.5\nwhile time.monotonic() < end:\n    s.wait(.0002)\n    s.clear()\n"
                 "signal.setitimer(signal.ITIMER_REAL, 0)\nprint('alive')\n")
        p = start(["-c", storm])
        try:
            self.assertEqual(p.communicate(timeout=20)[0].strip(), "alive")
        finally:
            p.kill()

    def test_waiting(self):
        s = Stop()
        begin = time.monotonic()
        self.assertFalse(s.wait(0.05))
        self.assertGreaterEqual(time.monotonic() - begin, 0.05)
        s.set()
        begin = time.monotonic()
        self.assertTrue(s.wait(30))
        self.assertLess(time.monotonic() - begin, 1)

    def test_both_processes_end_when_told_to(self):
        """Their database is empty, so they are in the loop that waits and tries again: the place where one hung."""
        folder = tempfile.mkdtemp(prefix="stop-")
        running = [start(["-m", f"esg_rag.{name}"], DATABASE_URL=f"sqlite:///{folder}/{name}{i}.sqlite3") for name in ("meter_watch", "document_worker") for i in range(3)]
        try:
            time.sleep(4)
            for i, p in enumerate(running):
                self.assertIsNone(p.poll(), "ended by itself")
                p.send_signal(signal.SIGTERM if i % 2 else signal.SIGINT)
                time.sleep(0.07)
            for p in running:
                self.assertEqual(p.wait(timeout=15), 0)
        finally:
            for p in running:
                p.kill()
                p.communicate()


class Killed(w.WatchCase):
    def test_an_orderly_stop_is_no_failure(self):
        self.on()
        self.addCleanup(watch.stop.clear)
        watch.stop.set()
        self.look(self.now)
        s = self.status()
        self.assertEqual((s["state"], s["failures"], s["last_error"], s["runs"][0]["result"], self.all(Incident, "id")), ("WAITING", 0, None, "INTERRUPTED", []))
        watch.stop.clear()
        self.assertTrue(self.look(self.now))  # the next process does not wait for the next round
        self.assertEqual(self.limits(), 1)

    @unittest.skipUnless(TEST_DB, "a second process needs a database that both can reach")
    def test_killed_in_the_middle_of_a_look(self):
        """kill -9 after the incidents and notices were written and before the commit: nothing of it stays, and another worker does the work once."""
        self.on()
        url = self.ServiceSession.kw["bind"].url.render_as_string(hide_password=False)
        halfway = ("import time\nfrom esg_rag import meter_watch as w\nreal = w._write_notices\n"
                   "def slow(db, *a):\n    real(db, *a)\n    db.flush()\n    print('halfway', flush=True)\n    time.sleep(60)\n"
                   "w._write_notices = slow\nw.look_once(worker='killed')\n")
        p = start(["-c", halfway], DATABASE_URL=url, ESG_NOTICE_TEST_FILE=str(self.file))
        try:
            self.assertEqual(p.stdout.readline().strip(), "halfway")
        finally:
            p.kill()
            p.communicate()
        self.assertEqual((self.all(Incident, "id"), self.all(Notice, "id"), self.lines()), ([], [], []))
        self.assertEqual(self.status()["state"], "RUNNING")  # until the lease ends nobody can know
        later = self.now + watch.LEASE + 2 * w.MINUTE
        with mock.patch.object(notice_sink, "TEST_FILE", self.file):
            self.assertTrue(self.look(later, "next"))
        self.assertEqual(sorted(self.all(MeterWatchRun, "result", "worker")), [("DONE", "next"), ("INTERRUPTED", "killed")])
        self.assertEqual((self.limits(), len(self.lines())), (1, 1))


if __name__ == "__main__":
    unittest.main()
