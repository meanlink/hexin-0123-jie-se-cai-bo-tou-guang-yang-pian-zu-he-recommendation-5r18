from runtime.dispatch import invoke
from runtime.errors import BusinessError
from tests.support import ServiceCase, contains


class OpeningTests(ServiceCase):
    def test_source_record_saved(self):
        result = invoke('register-opening', {'record_id': 'W-69', 'left': 3000, 'right': 3080, 'min_ppm': 600, 'max_ppm': 710, 'gap': 4, 'opening': 90, 'max_delta': 250}, 'operator', self.database)
        contains(self, result, {'record_id': 'W-69', 'left': 3000, 'right': 3080, 'min_ppm': 600, 'max_ppm': 710, 'gap': 4, 'opening': 90, 'max_delta': 250})

    def test_source_replay_is_idempotent(self):
        result = invoke('register-opening', {'record_id': 'W-69', 'left': 3000, 'right': 3080, 'min_ppm': 600, 'max_ppm': 710, 'gap': 4, 'opening': 90, 'max_delta': 250}, 'operator', self.database)
        contains(self, result, {'revision': 1})
        result = invoke('register-opening', {'record_id': 'W-69', 'left': 3000, 'right': 3080, 'min_ppm': 600, 'max_ppm': 710, 'gap': 4, 'opening': 90, 'max_delta': 250}, 'operator', self.database)
        contains(self, result, {'revision': 1})

    def test_invalid_source_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('register-opening', {'record_id': 'W-69', 'left': 3000, 'right': 3080, 'min_ppm': True, 'max_ppm': 710, 'gap': 4, 'opening': 90, 'max_delta': 250}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_source_write_requires_editor(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('register-opening', {'record_id': 'W-69-denied', 'left': 3000, 'right': 3080, 'min_ppm': 600, 'max_ppm': 710, 'gap': 4, 'opening': 90, 'max_delta': 250}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_min_transmission_cannot_exceed_max(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('register-opening', {'record_id': 'min_transmission_cannot_exceed_max', 'left': 3160, 'right': 3080, 'min_ppm': 800, 'max_ppm': 710, 'gap': 4, 'opening': 90, 'max_delta': 250}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'band')

    def test_no_room_for_leading_shims(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('register-opening', {'record_id': 'no_room_for_leading_shims', 'left': 3160, 'right': 3080, 'min_ppm': 600, 'max_ppm': 710, 'gap': 12, 'opening': 25, 'max_delta': 250}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'opening')

    def test_impossible_adjacency_detected(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('register-opening', {'record_id': 'impossible_adjacency_detected', 'left': 5900, 'right': 3080, 'min_ppm': 600, 'max_ppm': 710, 'gap': 4, 'opening': 90, 'max_delta': 250}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'neighbors')

    def test_history_requires_write_role(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('history-opening', {'record_id': 'W-69'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_new_record_has_history(self):
        result = invoke('register-opening', {'record_id': 'W-69', 'left': 3000, 'right': 3080, 'min_ppm': 600, 'max_ppm': 710, 'gap': 4, 'opening': 90, 'max_delta': 250}, 'operator', self.database)
        contains(self, result, {'record_id': 'W-69', 'revision': 1})
        result = invoke('history-opening', {'record_id': 'W-69'}, 'operator', self.database)
        contains(self, result, {'revision': 1, 'next_revision': None, 'history': [{'revision': 1, 'snapshot': {'left': 3000, 'right': 3080, 'min_ppm': 600, 'max_ppm': 710, 'gap': 4, 'opening': 90, 'max_delta': 250}}]})
        result = invoke('history-opening', {'record_id': 'W-69', 'after_revision': 1}, 'operator', self.database)
        contains(self, result, {'history': []})

    def test_partition_filter_rejects_non_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-opening', {'left': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        result = invoke('list-opening', {'left': 3000, 'after': 'zzzz'}, 'viewer', self.database)
        contains(self, result, {'items': [], 'next': None})

    def test_query_cursor_rejects_boolean(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-opening', {'limit': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-opening', {'after': []}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

