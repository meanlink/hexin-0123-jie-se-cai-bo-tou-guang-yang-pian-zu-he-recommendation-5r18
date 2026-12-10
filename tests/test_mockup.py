from runtime.dispatch import invoke
from runtime.errors import BusinessError
from tests.support import ServiceCase, contains


class MockupTests(ServiceCase):
    def test_source_record_saved(self):
        result = invoke('open-trial-board', {'record_id': 'B-25', 'spec': 'W-67', 'lamp': 'D65-7', 'observation_day': 13, 'limit': 3}, 'operator', self.database)
        contains(self, result, {'record_id': 'B-25', 'spec': 'W-67', 'lamp': 'D65-7', 'observation_day': 13, 'limit': 3})

    def test_source_replay_is_idempotent(self):
        result = invoke('open-trial-board', {'record_id': 'B-25', 'spec': 'W-67', 'lamp': 'D65-7', 'observation_day': 13, 'limit': 3}, 'operator', self.database)
        contains(self, result, {'revision': 1})
        result = invoke('open-trial-board', {'record_id': 'B-25', 'spec': 'W-67', 'lamp': 'D65-7', 'observation_day': 13, 'limit': 3}, 'operator', self.database)
        contains(self, result, {'revision': 1})

    def test_invalid_source_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('open-trial-board', {'record_id': 'B-25', 'spec': 'W-67', 'lamp': 'D65-7', 'observation_day': 13, 'limit': 0}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_source_write_requires_editor(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('open-trial-board', {'record_id': 'B-25-denied', 'spec': 'W-67', 'lamp': 'D65-7', 'observation_day': 13, 'limit': 3}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_future_calibration_not_accepted(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('open-trial-board', {'record_id': 'future_calibration_not_accepted', 'spec': 'W-67', 'lamp': 'D65-7', 'observation_day': 1, 'limit': 2}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'lamp_expired')

    def test_observations_expire_after_calibration(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('open-trial-board', {'record_id': 'observations_expire_after_calibration', 'spec': 'W-67', 'lamp': 'D65-7', 'observation_day': 40, 'limit': 2}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'lamp_expired')

    def test_nonexistent_opening_cannot_open_trial(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('open-trial-board', {'record_id': 'nonexistent_opening_cannot_open_trial', 'spec': 'lost', 'lamp': 'D65-7', 'observation_day': 13, 'limit': 2}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'reference')

    def test_history_requires_write_role(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('history-mockup', {'record_id': 'B-25'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_new_record_has_history(self):
        result = invoke('open-trial-board', {'record_id': 'B-25', 'spec': 'W-67', 'lamp': 'D65-7', 'observation_day': 13, 'limit': 3}, 'operator', self.database)
        contains(self, result, {'record_id': 'B-25', 'revision': 1})
        result = invoke('history-mockup', {'record_id': 'B-25'}, 'operator', self.database)
        contains(self, result, {'revision': 1, 'next_revision': None, 'history': [{'revision': 1, 'snapshot': {'spec': 'W-67', 'lamp': 'D65-7', 'observation_day': 13, 'limit': 3}}]})
        result = invoke('history-mockup', {'record_id': 'B-25', 'after_revision': 1}, 'operator', self.database)
        contains(self, result, {'history': []})

    def test_partition_filter_rejects_non_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-mockup', {'spec': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        result = invoke('list-mockup', {'spec': 'W-67', 'after': 'zzzz'}, 'viewer', self.database)
        contains(self, result, {'items': [], 'next': None})

    def test_query_cursor_rejects_boolean(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-mockup', {'limit': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-mockup', {'after': []}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

