import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from lifecycle_v3 import Lifecycle


class AutomationMetricsTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.engine = Lifecycle(self.root)
        self.engine.data['folders'] = {key: str(self.root / key) for key in ('A', 'B')}

    def move(self, name, project, automatic=False, crash=False):
        if not (self.root / name).exists():
            (self.root / name).write_text('sample')
        aid = self.engine.ingest(name)
        self.engine.data['assets'][aid]['project'] = project
        self.engine.execute(aid, self.engine.plan(aid), automatic=automatic, crash=crash)
        return aid

    def test_distinct_files_and_changes(self):
        aid = self.move('one.txt', 'A', automatic=True)
        self.move('two.txt', 'B', automatic=True)
        self.move('three.txt', 'B')
        self.engine.undo(aid)
        self.assertEqual(self.engine.automation_metrics(),
                         dict(moved=3, automatic=1, assisted=2, reclassified=0))
        self.move('one.txt', 'A')
        self.assertEqual(self.engine.automation_metrics()['reclassified'], 0)
        self.engine.undo(aid)
        self.move('one.txt', 'B')
        self.assertEqual(Lifecycle(self.root).automation_metrics(),
                         dict(moved=3, automatic=1, assisted=2, reclassified=1))

    def test_exclude_legacy_failed_and_rolled_back_moves(self):
        self.engine.data['journal'].append({'asset':'old', 'state':'done'})
        aid = self.move('batch.txt', 'A')
        self.engine.undo(aid, rollback=True)
        with self.assertRaises(RuntimeError):
            self.move('broken.txt', 'B', automatic=True, crash=True)
        self.assertEqual(Lifecycle(self.root).automation_metrics()['moved'], 0)
