import unittest
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "orders", Path(__file__).resolve().parents[1] / "custom_components/linchr/orders.py"
)
o = importlib.util.module_from_spec(spec)
spec.loader.exec_module(o)


class Orders(unittest.TestCase):
    def test_zone(self):
        a, b = o.window("2026-01-01T16:00:00Z", "2026-01-02T00:10:00+08:00")
        self.assertEqual((a.day, a.hour, b.minute), (2, 0, 10))
        for end in ("2026-01-03", "2026-01-01T16:00Z", "2026-03-30T16:00Z"):
            with self.assertRaises(ValueError):
                o.window("2026-01-01T16:00Z", end)

    def test_pages(self):
        data = {
            "orderList": [{"phone": "private", "power": "2.010", "gps": 0}],
            "total": "2",
        }
        r = o.project(data, 1, 1)
        self.assertFalse(r["complete"])
        self.assertEqual(
            r["orders"],
            [
                dict(
                    power="2.010",
                    orderid=None,
                    chargeway=None,
                    starttime=None,
                    endtime=None,
                )
            ],
        )
        self.assertTrue(o.project(data, 2, 1)["complete"])
        self.assertTrue(o.project({"total": 0}, 1, 2)["complete"])
        for invalid in [
            data,
            {},
            {"orderList": [{"orderid": {"private": True}}]},
            {"total": 1, "orderList": []},
        ]:
            with self.assertRaises(ValueError):
                o.project(invalid, 1, 2)
