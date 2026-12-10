"""台架对账:透光区间两头都收,封样位按最坏邻片色差定样。"""
import tracemalloc

from runtime import storage
from runtime.dispatch import invoke
from domain.commands import OPERATIONS
from tests.support import ServiceCase, contains

LAMP_FULL = {'record_id': 'L-6000', 'kelvin': 6500, 'illuminance': 6000, 'cert_day': 3, 'state': 'verified'}
LAMP_HALF = {'record_id': 'L-3000', 'kelvin': 6500, 'illuminance': 3000, 'cert_day': 3, 'state': 'verified'}
OPENING = {'record_id': 'W-1', 'left': 3200, 'right': 3000, 'min_ppm': 500, 'max_ppm': 600,
           'gap': 4, 'opening': 90, 'max_delta': 400}
# 甲片透光五成四、颜色贴两旁旧玻璃;乙片正好六成、颜色稍有差别。
STOCK = [('P-A', 3240, 3100), ('P-B', 3600, 3300)]
STOCK += [('P-C%d' % i, 3602, 3100) for i in range(255)]
STOCK += [('P-D%d' % i, 3604, 3100) for i in range(255)]


class ReconcileCase(ServiceCase):
    def stock(self, panes, lamps=(LAMP_FULL,), boards=()):
        with storage.transaction(self.database) as conn:
            for lamp in lamps:
                OPERATIONS['register-lamp'][0](conn, lamp, 'admin')
            OPERATIONS['register-opening'][0](conn, OPENING, 'admin')
            for pid, lux, kelvin in panes:
                OPERATIONS['catalog-pane'][0](conn, {'record_id': pid, 'lot': 'LOT-1', 'glass_code': 'amber',
                                                     'width': 70, 'chipping': 0, 'state': 'ready'}, 'admin')
                for lamp in lamps:
                    reading = {'record_id': 'S-%s-%s' % (pid, lamp['record_id']), 'sample': pid,
                               'lamp': lamp['record_id'], 'kelvin': kelvin, 'observed_day': 5,
                               'lux': lux * lamp['illuminance'] // 6000}
                    OPERATIONS['log-transmission'][0](conn, reading, 'admin')
            for board in boards:
                OPERATIONS['open-trial-board'][0](conn, board, 'admin')

    def board(self, record_id, lamp=LAMP_FULL['record_id'], limit=4):
        return {'record_id': record_id, 'spec': 'W-1', 'lamp': lamp, 'observation_day': 5, 'limit': limit}


class BandEdgeTests(ReconcileCase):
    def test_qualified_count_matches_bench(self):
        self.stock(STOCK[:4], boards=[self.board('B-FULL')])
        result = invoke('recommend-trial-board', {'record_id': 'B-FULL'}, 'viewer', self.database)
        contains(self, result, {'trial': [{'pane': 'P-A', 'per_mille': 540}, {'pane': 'P-B', 'per_mille': 600}]})

    def test_half_lamp_keeps_same_stock(self):
        self.stock(STOCK[:4], lamps=(LAMP_FULL, LAMP_HALF),
                   boards=[self.board('B-FULL'), self.board('B-HALF', lamp=LAMP_HALF['record_id'])])
        full = invoke('recommend-trial-board', {'record_id': 'B-FULL'}, 'viewer', self.database)
        half = invoke('recommend-trial-board', {'record_id': 'B-HALF'}, 'viewer', self.database)
        self.assertEqual([pane['pane'] for pane in full['trial']], [pane['pane'] for pane in half['trial']])

    def test_single_slot_seals_closest_color(self):
        self.stock(STOCK[:4], boards=[self.board('B-ONE', limit=1)])
        result = invoke('recommend-trial-board', {'record_id': 'B-ONE'}, 'viewer', self.database)
        contains(self, result, {'trial': [{'pane': 'P-A', 'per_mille': 540}]})

    def test_seal_retry_does_not_take_another_slot(self):
        self.stock(STOCK[:4], boards=[self.board('B-ONE', limit=1)])
        result = invoke('recommend-trial-board', {'record_id': 'B-ONE'}, 'viewer', self.database)
        contains(self, result, {'trial': [{'pane': 'P-A'}]})
        result = invoke('retire-pane', {'record_id': 'P-A', 'expected': 1}, 'admin', self.database)
        contains(self, result, {'revision': 2})
        result = invoke('recommend-trial-board', {'record_id': 'B-ONE'}, 'viewer', self.database)
        contains(self, result, {'trial': [{'pane': 'P-B', 'per_mille': 600}]})
        result = invoke('open-trial-board', self.board('B-ONE', limit=1), 'operator', self.database)
        contains(self, result, {'record_id': 'B-ONE', 'revision': 1})
        result = invoke('open-trial-board', self.board('B-ONE', limit=1), 'operator', self.database,
                        request_key='seal-B-ONE')
        contains(self, result, {'record_id': 'B-ONE', 'revision': 1})
        result = invoke('open-trial-board', self.board('B-ONE', limit=1), 'operator', self.database,
                        request_key='seal-B-ONE')
        contains(self, result, {'record_id': 'B-ONE', 'revision': 1})


class ScaleTests(ReconcileCase):
    def test_single_slot_recommend_memory_bounded(self):
        self.stock(STOCK, boards=[self.board('B-ONE', limit=1)])
        invoke('recommend-trial-board', {'record_id': 'B-ONE'}, 'viewer', self.database)
        tracemalloc.start()
        try:
            result = invoke('recommend-trial-board', {'record_id': 'B-ONE'}, 'viewer', self.database)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        contains(self, result, {'trial': [{'pane': 'P-A', 'per_mille': 540}]})
        self.assertLessEqual(peak, 96 * 1024)
