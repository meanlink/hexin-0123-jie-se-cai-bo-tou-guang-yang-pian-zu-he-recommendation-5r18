from runtime.dispatch import invoke
from runtime.errors import BusinessError
from tests.support import ServiceCase, contains


class TransmissionTests(ServiceCase):
    def test_source_record_saved(self):
        result = invoke('log-transmission', {'record_id': 'S-91', 'sample': 'G-5', 'lamp': 'D65-7', 'lux': 230, 'kelvin': 3022, 'observed_day': 9}, 'operator', self.database)
        contains(self, result, {'record_id': 'S-91', 'sample': 'G-5', 'lamp': 'D65-7', 'lux': 230, 'kelvin': 3022, 'observed_day': 9})

    def test_source_replay_is_idempotent(self):
        result = invoke('log-transmission', {'record_id': 'S-91', 'sample': 'G-5', 'lamp': 'D65-7', 'lux': 230, 'kelvin': 3022, 'observed_day': 9}, 'operator', self.database)
        contains(self, result, {'revision': 1})
        result = invoke('log-transmission', {'record_id': 'S-91', 'sample': 'G-5', 'lamp': 'D65-7', 'lux': 230, 'kelvin': 3022, 'observed_day': 9}, 'operator', self.database)
        contains(self, result, {'revision': 1})

    def test_invalid_source_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('log-transmission', {'record_id': 'S-91', 'sample': 'G-5', 'lamp': 'D65-7', 'lux': 230, 'kelvin': 10, 'observed_day': 9}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_source_write_requires_editor(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('log-transmission', {'record_id': 'S-91-denied', 'sample': 'G-5', 'lamp': 'D65-7', 'lux': 230, 'kelvin': 3022, 'observed_day': 9}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_sensor_saturation_cannot_inflate_brightness(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('log-transmission', {'record_id': 'sensor_saturation_cannot_inflate_brightness', 'sample': 'G-5', 'lamp': 'D65-7', 'lux': 800, 'kelvin': 3022, 'observed_day': 8}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'lux')

    def test_sampling_before_certification_denied(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('log-transmission', {'record_id': 'sampling_before_certification_denied', 'sample': 'G-5', 'lamp': 'D65-7', 'lux': 230, 'kelvin': 3022, 'observed_day': 6}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'lamp_expired')

    def test_implausible_kelvin_rejected(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('log-transmission', {'record_id': 'implausible_kelvin_rejected', 'sample': 'G-5', 'lamp': 'D65-7', 'lux': 230, 'kelvin': 8050, 'observed_day': 8}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'sensor')

    def test_history_requires_write_role(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('history-transmission', {'record_id': 'S-91'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_new_record_has_history(self):
        result = invoke('log-transmission', {'record_id': 'S-91', 'sample': 'G-5', 'lamp': 'D65-7', 'lux': 230, 'kelvin': 3022, 'observed_day': 9}, 'operator', self.database)
        contains(self, result, {'record_id': 'S-91', 'revision': 1})
        result = invoke('history-transmission', {'record_id': 'S-91'}, 'operator', self.database)
        contains(self, result, {'revision': 1, 'next_revision': None, 'history': [{'revision': 1, 'snapshot': {'sample': 'G-5', 'lamp': 'D65-7', 'lux': 230, 'kelvin': 3022, 'observed_day': 9}}]})
        result = invoke('history-transmission', {'record_id': 'S-91', 'after_revision': 1}, 'operator', self.database)
        contains(self, result, {'history': []})

    def test_partition_filter_rejects_non_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-transmission', {'sample': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        result = invoke('list-transmission', {'sample': 'G-5', 'after': 'zzzz'}, 'viewer', self.database)
        contains(self, result, {'items': [], 'next': None})

    def test_query_cursor_rejects_boolean(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-transmission', {'limit': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-transmission', {'after': []}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

