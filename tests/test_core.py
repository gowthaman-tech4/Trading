"""Unit tests for the modular DelexCryptOSBot v2.0.6 package."""

import os
import tempfile
import unittest
from unittest.mock import MagicMock

import numpy as np

from delex_bot.config import BOT_RELEASE, LOT_BTC
from delex_bot.engine import Engine
from delex_bot.utils import conversion_gate_passes, intrinsic, pnl_curve


class TestUtilsAndMath(unittest.TestCase):
    def test_conversion_gate_passes(self):
        self.assertTrue(conversion_gate_passes(10.0, 8.0))
        self.assertTrue(conversion_gate_passes(8.0, 8.0))
        self.assertFalse(conversion_gate_passes(7.99, 8.0))
        # Zero floor allows zero or positive projected conversion
        self.assertTrue(conversion_gate_passes(0.0, -5.0))

    def test_intrinsic_and_pnl_curve(self):
        xs = np.array([58000.0, 60000.0, 62000.0])
        call_intr = intrinsic("C", 60000.0, xs)
        put_intr = intrinsic("P", 60000.0, xs)
        np.testing.assert_array_equal(call_intr, [0.0, 0.0, 2000.0])
        np.testing.assert_array_equal(put_intr, [2000.0, 0.0, 0.0])

        legs = [{"side": "S", "kind": "C", "strike": 60000.0, "entry": 500.0, "lots": 100}]
        curve = pnl_curve(legs, booked=0.0, xs=xs)
        # At 60000: (0 - 500) * -1 * 100 * 0.001 = +50.0
        self.assertAlmostEqual(curve[1], 50.0)
        # At 62000: (2000 - 500) * -1 * 0.1 = -150.0
        self.assertAlmostEqual(curve[2], -150.0)


class TestEngineAndReconciliation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.orig_cwd = os.getcwd()
        self.eng = Engine("Paper Trade")
        self.eng.state_file = os.path.join(self.tmp.name, "state.json")
        self.eng.log_json = os.path.join(self.tmp.name, "log.json")
        self.eng.log_txt = os.path.join(self.tmp.name, "log.txt")
        self.eng.trade_xlsx = os.path.join(self.tmp.name, "trades.xlsx")

    def tearDown(self):
        self.tmp.cleanup()

    def test_release_version(self):
        self.assertEqual(BOT_RELEASE, "v2.0.6")

    def test_protection_state_zero_floor_unarmed(self):
        self.eng.s["locked_strangle_floor"] = 0.0
        self.eng.s["tp"] = 20.0
        self.eng.s["tp_armed"] = False
        self.eng.s["fly_max_loss"] = 50.0
        st = self.eng.protection_state(net_exec=5.0, net_mark=5.0)
        self.assertEqual(st["floor"], 0.0)
        self.assertIsNone(st["trigger"])
        self.assertAlmostEqual(st["risk_stop"], -25.0)

    def test_protection_state_armed_ladder(self):
        self.eng.s["locked_strangle_floor"] = 40.0
        self.eng.s["tp"] = 60.0
        self.eng.s["tp_armed"] = True
        self.eng.s["fly_net_peak"] = 260.0  # hits 250 milestone -> 85% retention
        st = self.eng.protection_state(net_exec=250.0, net_mark=250.0)
        expected_floor = 60.0 + (260.0 - 60.0) * 0.85
        self.assertAlmostEqual(st["floor"], expected_floor)
        self.assertIsNotNone(st["trigger"])
        self.assertGreater(st["trigger"], st["floor"])

    def test_reconciliation_prefers_terminal_history_over_stale_open(self):
        mock_client = MagicMock()
        mock_client.order_status.return_value = {
            "result": {"id": 123, "state": "open", "size": 10, "filled_size": 0}
        }
        mock_client.active_orders.return_value = {"result": []}
        mock_client.order_history.return_value = {
            "result": [
                {"id": 123, "state": "closed", "size": 10, "filled_size": 10, "average_fill_price": 125.5}
            ]
        }
        self.eng.client = mock_client
        best, source = self.eng._lookup_order_reconciled(123)
        self.assertEqual(source, "ORDER_HISTORY")
        self.assertEqual(best["state"], "closed")
        self.assertEqual(best["average_fill_price"], 125.5)


if __name__ == "__main__":
    unittest.main()
