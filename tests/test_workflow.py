from runtime.dispatch import invoke
from runtime.errors import BusinessError
from tests.support import ServiceCase, contains


class WorkflowTests(ServiceCase):
    def test_current_result_with_lineage(self):
        result = invoke('recommend-trial-board', {'record_id': 'B-23'}, 'viewer', self.database)
        contains(self, result, {'trial': [{'pane': 'G-5', 'worst_delta': 138, 'margin': 7, 'per_mille': 657}]})
        result = invoke('read-transmission', {'record_id': 'S-90'}, 'viewer', self.database)
        contains(self, result, {'per_mille': 657})
        result = invoke('pane-trim', {'record_id': 'G-5'}, 'viewer', self.database)
        contains(self, result, {'usable_mm': 75})
        result = invoke('measure-cut-budget', {'record_id': 'W-67'}, 'viewer', self.database)
        contains(self, result, {'width_budget': 82})

    def test_source_transition_removes_dependent_result(self):
        result = invoke('recommend-trial-board', {'record_id': 'B-23'}, 'viewer', self.database)
        contains(self, result, {'trial': [{'pane': 'G-5', 'worst_delta': 138, 'margin': 7, 'per_mille': 657}]})
        result = invoke('retire-pane', {'record_id': 'G-5', 'expected': 1}, 'admin', self.database)
        contains(self, result, {'revision': 2})
        with self.assertRaises(BusinessError) as rejected:
            invoke('recommend-trial-board', {'record_id': 'B-23'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'no_fit')

    def test_permission_preserves_live_result(self):
        result = invoke('recommend-trial-board', {'record_id': 'B-23'}, 'viewer', self.database)
        contains(self, result, {'trial': [{'pane': 'G-5', 'worst_delta': 138, 'margin': 7, 'per_mille': 657}]})
        with self.assertRaises(BusinessError) as rejected:
            invoke('retire-pane', {'record_id': 'G-5', 'expected': 1}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')
        result = invoke('recommend-trial-board', {'record_id': 'B-23'}, 'viewer', self.database)
        contains(self, result, {'trial': [{'pane': 'G-5', 'worst_delta': 138, 'margin': 7, 'per_mille': 657}]})
        result = invoke('read-transmission', {'record_id': 'S-90'}, 'viewer', self.database)
        contains(self, result, {'per_mille': 657})
        result = invoke('pane-trim', {'record_id': 'G-5'}, 'viewer', self.database)
        contains(self, result, {'usable_mm': 75})
        result = invoke('measure-cut-budget', {'record_id': 'W-67'}, 'viewer', self.database)
        contains(self, result, {'width_budget': 82})

    def test_stale_update_leaves_result_and_versions(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('retire-pane', {'record_id': 'G-5', 'expected': 99}, 'admin', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'stale')
        result = invoke('recommend-trial-board', {'record_id': 'B-23'}, 'viewer', self.database)
        contains(self, result, {'trial': [{'pane': 'G-5', 'worst_delta': 138, 'margin': 7, 'per_mille': 657}]})
        result = invoke('read-transmission', {'record_id': 'S-90'}, 'viewer', self.database)
        contains(self, result, {'per_mille': 657})
        result = invoke('pane-trim', {'record_id': 'G-5'}, 'viewer', self.database)
        contains(self, result, {'usable_mm': 75})
        result = invoke('measure-cut-budget', {'record_id': 'W-67'}, 'viewer', self.database)
        contains(self, result, {'width_budget': 82})

    def test_repeat_read_cannot_outlive_source(self):
        result = invoke('recommend-trial-board', {'record_id': 'B-23'}, 'viewer', self.database)
        contains(self, result, {'trial': [{'pane': 'G-5', 'worst_delta': 138, 'margin': 7, 'per_mille': 657}]})
        result = invoke('recommend-trial-board', {'record_id': 'B-23'}, 'viewer', self.database)
        contains(self, result, {'trial': [{'pane': 'G-5', 'worst_delta': 138, 'margin': 7, 'per_mille': 657}]})
        result = invoke('retire-pane', {'record_id': 'G-5', 'expected': 1}, 'admin', self.database)
        contains(self, result, {'revision': 2})
        with self.assertRaises(BusinessError) as rejected:
            invoke('recommend-trial-board', {'record_id': 'B-23'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'no_fit')
        with self.assertRaises(BusinessError) as rejected:
            invoke('recommend-trial-board', {'record_id': 'B-23'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'no_fit')

    def test_unknown_endpoint_rejects_missing_record(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('recommend-trial-board', {'record_id': 'missing'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 404)
        self.assertEqual(rejected.exception.code, 'not_found')

    def test_repeated_transition_must_match_current_revision(self):
        result = invoke('retire-pane', {'record_id': 'G-5', 'expected': 1}, 'admin', self.database)
        contains(self, result, {'revision': 2})
        with self.assertRaises(BusinessError) as rejected:
            invoke('retire-pane', {'record_id': 'G-5', 'expected': 1}, 'admin', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'stale')
        with self.assertRaises(BusinessError) as rejected:
            invoke('recommend-trial-board', {'record_id': 'B-23'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'no_fit')

    def test_bad_context_identifier_rejected(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('recommend-trial-board', {'record_id': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

