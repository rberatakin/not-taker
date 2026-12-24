"""Synthetic microphone activity tests. Never call a hardware API."""
import os
import unittest
from unittest.mock import Mock

from micwatch import Watcher


class WatcherTests(unittest.TestCase):
    def setUp(self):
        self.a = os.getpid() + 1
        self.b = os.getpid() + 2
        self.read = Mock()
        self.w = Watcher(self.read)
        self.addCleanup(self.w.close)

    def polls(self, *samples):
        self.read.side_effect = samples
        return [self.w.poll() for _ in samples]

    def test_own_and_system_sessions_ignored(self):
        self.assertEqual(self.polls([os.getpid(), 0], [os.getpid(), 0]), [False, False])

    def test_short_mic_probe_ignored(self):
        self.assertEqual(self.polls([], [self.a], []), [False] * 3)

    def test_sustained_activity_only_once(self):
        a = [self.a]
        self.assertEqual(self.polls(a, a, a, a), [False, True, False, False])

    def test_other_app_can_join(self):
        a = [self.a]
        both = [self.a, self.b]
        self.assertEqual(self.polls(a, a, both, both), [False, True, False, True])

    def test_dropout_does_not_repeat(self):
        a = [self.a]
        self.assertEqual(self.polls(a, a, [], a, a), [False, True, False, False, False])

    def test_mic_reopened(self):
        a = [self.a]
        self.assertEqual(self.polls(a, a, [], [], a, a), [False, True, False, False, False, True])

    def test_simultaneous_devices_merge(self):
        both = [self.a, self.a, self.b]
        self.assertEqual(self.polls(both, both, both), [False, True, False])

    def test_disabled_skips_read_then_consumes_one_snapshot(self):
        self.assertFalse(self.w.poll(enabled=False))
        self.read.assert_not_called()
        a = [self.a]
        self.assertEqual(self.polls(a, a, [], [], a, a), [False, False, False, False, False, True])

    def test_read_failure_recovers_without_leaking_details(self):
        self.read.side_effect = OSError("Sensitive details")
        self.assertFalse(self.w.poll())
        self.assertIsNotNone(self.w.error)
        self.assertNotIn("Sensitive", self.w.error)
        self.assertEqual(self.polls([self.a], [self.a]), [False, True])
        self.assertIsNone(self.w.error)

    def test_close_idempotent(self):
        self.w.close()
        self.w.close()
        self.assertFalse(self.w.poll())
        self.read.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
