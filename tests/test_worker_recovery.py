import unittest
from nexusops import recovery
class WorkerRecoveryTests(unittest.TestCase):
    def test_actual_loopback_worker_replacement(self):
        run=getattr(recovery,"recover_worker",recovery.simulate_recovery)
        result=run(approved=True)
        self.assertEqual(result["mode"],"local_worker")
        self.assertEqual(result["status"],"recovered")
        self.assertEqual(result["before"]["http_status"],503)
        self.assertEqual(result["after"]["http_status"],200)
        self.assertNotEqual(result["before"]["pid"],result["after"]["pid"])
        self.assertTrue(result["cleaned_up"])
    def test_failure_rollback_and_no_approval(self):
        run=getattr(recovery,"recover_worker",recovery.simulate_recovery)
        denied=run(approved=False)
        self.assertEqual(denied["status"],"approval_required")
        self.assertEqual(denied["before"],denied["after"])
        failed=run(approved=True,persistent_fault=True)
        self.assertEqual(failed["status"],"rolled_back")
        self.assertEqual(failed["before"],failed["after"])
        self.assertTrue(failed["cleaned_up"])
