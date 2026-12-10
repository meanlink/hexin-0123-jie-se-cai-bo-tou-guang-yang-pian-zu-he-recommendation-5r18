from runtime.dispatch import invoke
from runtime.errors import BusinessError
from tests.support import ServiceCase, contains


class PaneTests(ServiceCase):
    def test_source_record_saved(self):
        result = invoke('catalog-pane', {'record_id': 'G-6', 'lot': 'LOT-R', 'glass_code': 'amber', 'width': 73, 'chipping': 0, 'state': 'ready'}, 'operator', self.database)
        contains(self, result, {'record_id': 'G-6', 'lot': 'LOT-R', 'glass_code': 'amber', 'width': 73, 'chipping': 0, 'state': 'ready'})

    def test_source_replay_is_idempotent(self):
        result = invoke('catalog-pane', {'record_id': 'G-6', 'lot': 'LOT-R', 'glass_code': 'amber', 'width': 73, 'chipping': 0, 'state': 'ready'}, 'operator', self.database)
        contains(self, result, {'revision': 1})
        result = invoke('catalog-pane', {'record_id': 'G-6', 'lot': 'LOT-R', 'glass_code': 'amber', 'width': 73, 'chipping': 0, 'state': 'ready'}, 'operator', self.database)
        contains(self, result, {'revision': 1})

    def test_invalid_source_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('catalog-pane', {'record_id': 'G-6', 'lot': 'LOT-R', 'glass_code': 'amber', 'width': 5, 'chipping': 0, 'state': 'ready'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_source_write_requires_editor(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('catalog-pane', {'record_id': 'G-6-denied', 'lot': 'LOT-R', 'glass_code': 'amber', 'width': 73, 'chipping': 0, 'state': 'ready'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_broken_pane_leaves_no_core(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('catalog-pane', {'record_id': 'broken_pane_leaves_no_core', 'lot': 'LOT-R', 'glass_code': 'amber', 'width': 30, 'chipping': 15, 'state': 'ready'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'chip')

    def test_retired_stock_rejected(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('catalog-pane', {'record_id': 'retired_stock_rejected', 'lot': 'LOT-R', 'glass_code': 'amber', 'width': 75, 'chipping': 0, 'state': 'retired'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'state')

    def test_class_code_must_be_explicit(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('catalog-pane', {'record_id': 'class_code_must_be_explicit', 'lot': 'LOT-R', 'glass_code': '', 'width': 75, 'chipping': 0, 'state': 'ready'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_history_requires_write_role(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('history-pane', {'record_id': 'G-6'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_new_record_has_history(self):
        result = invoke('catalog-pane', {'record_id': 'G-6', 'lot': 'LOT-R', 'glass_code': 'amber', 'width': 73, 'chipping': 0, 'state': 'ready'}, 'operator', self.database)
        contains(self, result, {'record_id': 'G-6', 'revision': 1})
        result = invoke('history-pane', {'record_id': 'G-6'}, 'operator', self.database)
        contains(self, result, {'revision': 1, 'next_revision': None, 'history': [{'revision': 1, 'snapshot': {'lot': 'LOT-R', 'glass_code': 'amber', 'width': 73, 'chipping': 0, 'state': 'ready'}}]})
        result = invoke('history-pane', {'record_id': 'G-6', 'after_revision': 1}, 'operator', self.database)
        contains(self, result, {'history': []})

    def test_partition_filter_rejects_non_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-pane', {'lot': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        result = invoke('list-pane', {'lot': 'LOT-R', 'after': 'zzzz'}, 'viewer', self.database)
        contains(self, result, {'items': [], 'next': None})

    def test_query_cursor_rejects_boolean(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-pane', {'limit': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-pane', {'after': []}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

