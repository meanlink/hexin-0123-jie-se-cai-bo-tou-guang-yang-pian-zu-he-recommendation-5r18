from runtime.dispatch import invoke
from runtime.errors import BusinessError
from tests.support import ServiceCase, contains


class LampTests(ServiceCase):
    def test_source_record_saved(self):
        result = invoke('register-lamp', {'record_id': 'D50-8', 'kelvin': 5000, 'illuminance': 350, 'cert_day': 7, 'state': 'verified'}, 'operator', self.database)
        contains(self, result, {'record_id': 'D50-8', 'kelvin': 5000, 'illuminance': 350, 'cert_day': 7, 'state': 'verified'})

    def test_source_replay_is_idempotent(self):
        result = invoke('register-lamp', {'record_id': 'D50-8', 'kelvin': 5000, 'illuminance': 350, 'cert_day': 7, 'state': 'verified'}, 'operator', self.database)
        contains(self, result, {'revision': 1})
        result = invoke('register-lamp', {'record_id': 'D50-8', 'kelvin': 5000, 'illuminance': 350, 'cert_day': 7, 'state': 'verified'}, 'operator', self.database)
        contains(self, result, {'revision': 1})

    def test_invalid_source_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('register-lamp', {'record_id': 'D50-8', 'kelvin': 5000, 'illuminance': 0, 'cert_day': 7, 'state': 'verified'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_source_write_requires_editor(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('register-lamp', {'record_id': 'D50-8-denied', 'kelvin': 5000, 'illuminance': 350, 'cert_day': 7, 'state': 'verified'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_unstable_cold_lamp_rejected(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('register-lamp', {'record_id': 'unstable_cold_lamp_rejected', 'kelvin': 6500, 'illuminance': 75, 'cert_day': 7, 'state': 'verified'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'baseline')

    def test_expired_certificate_not_accepted(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('register-lamp', {'record_id': 'expired_certificate_not_accepted', 'kelvin': 6500, 'illuminance': 350, 'cert_day': 7, 'state': 'expired'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'state')

    def test_certification_day_is_positive(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('register-lamp', {'record_id': 'certification_day_is_positive', 'kelvin': 6500, 'illuminance': 350, 'cert_day': 0, 'state': 'verified'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_history_requires_write_role(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('history-lamp', {'record_id': 'D50-8'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_new_record_has_history(self):
        result = invoke('register-lamp', {'record_id': 'D50-8', 'kelvin': 5000, 'illuminance': 350, 'cert_day': 7, 'state': 'verified'}, 'operator', self.database)
        contains(self, result, {'record_id': 'D50-8', 'revision': 1})
        result = invoke('history-lamp', {'record_id': 'D50-8'}, 'operator', self.database)
        contains(self, result, {'revision': 1, 'next_revision': None, 'history': [{'revision': 1, 'snapshot': {'kelvin': 5000, 'illuminance': 350, 'cert_day': 7, 'state': 'verified'}}]})
        result = invoke('history-lamp', {'record_id': 'D50-8', 'after_revision': 1}, 'operator', self.database)
        contains(self, result, {'history': []})

    def test_partition_filter_rejects_non_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-lamp', {'kelvin': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        result = invoke('list-lamp', {'kelvin': 5000, 'after': 'zzzz'}, 'viewer', self.database)
        contains(self, result, {'items': [], 'next': None})

    def test_query_cursor_rejects_boolean(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-lamp', {'limit': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-lamp', {'after': []}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

