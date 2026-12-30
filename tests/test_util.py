"""纯函数单元测试（不依赖 Home Assistant）。

运行：
    python -m unittest discover -s tests -v
"""
from __future__ import annotations

import importlib.util
from datetime import datetime, timedelta, timezone
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
UTIL_PATH = ROOT / "custom_components" / "linchr" / "util.py"

spec = importlib.util.spec_from_file_location("linchr_util", UTIL_PATH)
assert spec and spec.loader
util = importlib.util.module_from_spec(spec)
sys.modules["linchr_util"] = util
spec.loader.exec_module(util)


class PasswordTests(unittest.TestCase):
    def test_md5_of_common_password(self):
        self.assertEqual(
            util.password_to_md5("123456"),
            "e10adc3949ba59abbe56e057f20f883e",
        )

    def test_md5_strips_spaces(self):
        self.assertEqual(util.password_to_md5(" 123456 "), util.password_to_md5("123456"))

    def test_mask_phone(self):
        self.assertEqual(util.mask_phone("13800000000"), "138****0000")


class DurationTests(unittest.TestCase):
    def test_colon_format(self):
        self.assertEqual(util.parse_duration_minutes("12:46:51"), 766.9)

    def test_chinese_minutes(self):
        self.assertEqual(util.parse_duration_minutes("0小时0分钟"), 0.0)
        self.assertEqual(util.parse_duration_minutes("1小时5分钟30秒"), 65.5)

    def test_empty(self):
        self.assertIsNone(util.parse_duration_minutes(None))
        self.assertIsNone(util.parse_duration_minutes(""))
        self.assertIsNone(util.parse_duration_minutes("abc"))


class DatetimeTests(unittest.TestCase):
    def test_seven_digit_fraction(self):
        parsed = util.parse_iso_datetime("2026-11-29T23:08:52.9587166+08:00")
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed.isoformat(), "2026-11-29T23:08:52.958716+08:00")

    def test_plain_and_zulu(self):
        self.assertEqual(
            util.parse_iso_datetime("2026-11-29T15:08:52Z").isoformat(),
            "2026-11-29T15:08:52+00:00",
        )
        self.assertIsNone(util.parse_iso_datetime("not a time"))


class SwitchAndReserveTests(unittest.TestCase):
    def test_switch(self):
        self.assertTrue(util.switch_is_on({"value": "1"}))
        self.assertFalse(util.switch_is_on({"value": "0"}))
        self.assertIsNone(util.switch_is_on({}))
        self.assertIsNone(util.switch_is_on(None))

    def test_reserve_window(self):
        reserve = {
            "starthour": 22,
            "startminute": 10,
            "endhour": 0,
            "endminute": 0,
        }
        self.assertEqual(util.reserve_window(reserve), "22:10-00:00")
        self.assertIsNone(util.reserve_window({}))

    def test_reserve_clock(self):
        reserve = {
            "starthour": 22,
            "startminute": 10,
            "endhour": 0,
            "endminute": 30,
        }
        self.assertEqual(str(util.reserve_clock(reserve, start=True)), "22:10:00")
        self.assertEqual(str(util.reserve_clock(reserve, start=False)), "00:30:00")
        self.assertIsNone(util.reserve_clock({}, start=True))
        self.assertIsNone(util.reserve_clock(None, start=False))


class OrderTests(unittest.TestCase):
    ORDERS = {
        "total": 3,
        "orderList": [
            {"starttime": "2026-11-29 01:38:32", "power": 14.606},
            {"starttime": "2026-11-22 22:10:03", "power": 16.831},
            {"starttime": "2026-11-22 12:27:59", "power": 3.81},
        ],
    }

    def test_stats(self):
        total, count, last = util.order_stats(self.ORDERS)
        self.assertEqual(count, 3)
        self.assertAlmostEqual(total, 35.247, places=3)
        self.assertAlmostEqual(last, 14.606, places=3)

    def test_empty(self):
        self.assertEqual(util.order_stats(None), (0.0, 0, None))


class StatusTests(unittest.TestCase):
    def test_connector_is_independent_of_charging_cycle(self):
        records = [(4, 0, 0), ("2", "0", "0"), (1, 1, 0.25), (3, 2, 3.16),
                   (2, 3, 0), (2, 0, 0), ("4", "3", 0)]
        self.assertEqual(
            [util.plug_state(dict(gunStatus=g, chargeStatus=c, power=p))
             for g, c, p in records],
            ["disconnected"] + ["connected"] * 5 + ["disconnected"],
        )

    def test_ambiguous_connector_signals_are_unknown(self):
        for item in (None, {}, {"gunStatus": 2}, {"gunStatus": 4, "chargeStatus": 0}):
            self.assertIsNone(util.plug_state(item))
        for g, c, p in [(1, 0, 0), (4, 1, 0), (4, 0, 3.1), (4, 0, "nan"),
                        (4, 0, -1), (4, 3, "invalid"), (4, 0, False), (2, 4, 0), (True, 1, 0)]:
            with self.subTest(g=g, c=c, p=p):
                self.assertIsNone(util.plug_state(dict(gunStatus=g, chargeStatus=c, power=p)))

    def test_plug_transition_while_idle(self):
        for code, key in [(4, "idle"), (2, "plugged"), ("4", "idle"), ("2", "plugged")]:
            with self.subTest(code=code):
                self.assertEqual(
                    util.gun_status_key({"power": 0, "chargeStatus": 0, "gunStatus": code}),
                    key,
                )

    def test_charge_status_precedes_connector(self):
        for code, key in [(1, "charging"), ("2", "charging"), (3, "finished"),
                          (4, "fault"), (5, "fault")]:
            self.assertEqual(util.gun_status_key({"chargeStatus": code, "gunStatus": 4}), key)
        self.assertIsNone(util.gun_status_key({"gunStatus": 2.9}))

    def test_charging_by_power(self):
        self.assertEqual(
            util.gun_status_key({"power": 3.4, "chargeStatus": 0, "gunStatus": 2}),
            "charging",
        )

    def test_charge_status_finished(self):
        self.assertEqual(
            util.gun_status_key({"power": 0.0, "chargeStatus": 3, "gunStatus": 4}),
            "finished",
        )

    def test_missing(self):
        self.assertIsNone(util.gun_status_key({}))

    def test_all_outputs_are_valid_enum_options(self):
        samples = [
            {"power": 0, "chargeStatus": 0, "gunStatus": 4},
            {"power": 3, "chargeStatus": 1},
            {"power": 0, "chargeStatus": 3},
            {"power": 0, "chargeStatus": 4},
            {"power": 0, "gunStatus": 4},
        ]
        for sample in samples:
            value = util.gun_status_key(sample)
            self.assertIn(value, util.STATUS_OPTIONS)


class TrafficCardTests(unittest.TestCase):
    SAMPLE = "您好！您的卡已续费成功，有效期至 到期时间:09/30/2027 23:59:59，请知悉。"

    def test_parse_expiry(self):
        dt = util.parse_card_expiry(self.SAMPLE)
        self.assertIsNotNone(dt)
        self.assertEqual((dt.year, dt.month, dt.day), (2027, 9, 30))
        self.assertEqual((dt.hour, dt.minute), (23, 59))

    def test_expiry_in_beijing_even_on_utc_host(self):
        expiry = util.parse_card_expiry("到期时间：01/01/2028 00:00:00")
        self.assertEqual(expiry.utcoffset(), timedelta(hours=8))
        self.assertEqual(util.days_until(expiry, datetime(2027, 12, 31, 16, tzinfo=timezone.utc)), 0)
        self.assertIsInstance(util.days_until(expiry), int)

    def test_parse_expiry_chinese_colon(self):
        self.assertIsNotNone(util.parse_card_expiry("到期时间：10/01/2028 00:00:00"))

    def test_parse_expiry_missing(self):
        self.assertIsNone(util.parse_card_expiry(None))
        self.assertIsNone(util.parse_card_expiry("无到期信息"))

    def test_days_until(self):
        base = util.parse_card_expiry(self.SAMPLE)
        self.assertEqual(util.days_until(base, base), 0)
        self.assertEqual(util.days_until(base, base.replace(month=8)), 31)
        self.assertLess(util.days_until(base.replace(year=2026, month=11, day=1), base), 0)


class SummmarizeTests(unittest.TestCase):
    def test_by_year_and_total(self):
        rows = [
            {"starttime": "2024-10-05 08:00:00", "power": 10.0},
            {"starttime": "2024-12-31 23:59:59", "power": 5.5},
            {"starttime": "2025-01-01 00:00:01", "power": 20.25},
            {"starttime": "2026-03-01 12:00:00", "power": 30.0},
        ]
        summary = util.summarize_orders(rows)
        self.assertAlmostEqual(summary["total_energy"], 65.75, places=3)
        self.assertEqual(summary["sessions"], 4)
        self.assertEqual(
            summary["by_year"],
            {
                "2024": {"energy": 15.5, "sessions": 2},
                "2025": {"energy": 20.25, "sessions": 1},
                "2026": {"energy": 30.0, "sessions": 1},
            },
        )
        self.assertEqual(summary["first"], "2024-10-05 08:00:00")
        self.assertEqual(summary["last"], "2026-03-01 12:00:00")

    def test_empty(self):
        summary = util.summarize_orders([])
        self.assertEqual(summary["sessions"], 0)
        self.assertEqual(summary["total_energy"], 0.0)
        self.assertIsNone(summary["first"])
        self.assertEqual(summary["by_year"], {})


class HistoryWindowTests(unittest.TestCase):
    def test_default_three_years(self):
        self.assertEqual(util.history_start_year(2024, 3, 2026), 2024)

    def test_lookback_clamped_by_band_year(self):
        # 入网 2025 年，选近 5 年也只能从 2025 开始
        self.assertEqual(util.history_start_year(2025, 5, 2026), 2025)

    def test_one_year(self):
        self.assertEqual(util.history_start_year(2024, 1, 2026), 2026)

    def test_zero_means_everything(self):
        self.assertEqual(util.history_start_year(2024, 0, 2026), 2024)

    def test_zero_without_band_falls_back(self):
        self.assertEqual(util.history_start_year(None, 0, 2026), 2024)

    def test_never_beyond_this_year(self):
        self.assertEqual(util.history_start_year(2030, 0, 2026), 2026)


class OrderStatisticTests(unittest.TestCase):
    def test_points_sorted_with_cumulative_sum(self):
        rows = [
            {"starttime": "2026-01-02 10:00:00", "power": 5.0},
            {"starttime": "2026-01-01 10:00:00", "power": 3.0},
            {"starttime": "2026-01-03 10:00:00", "power": 0},
        ]
        points = util.order_statistic_points(rows)
        self.assertEqual([p["state"] for p in points], [3.0, 5.0])
        self.assertEqual([p["sum"] for p in points], [3.0, 8.0])
        self.assertEqual(points[0]["start"].hour, 10)

    def test_same_second_orders_and_hour_boundaries(self):
        rows = [
            {"starttime": "2026-04-02 00:00:00", "power": "0.001"},
            {"starttime": "2026-04-01 23:59:59", "power": 1.222},
            {"starttime": "2026-04-01 23:59:59", "power": 2.331},
            {"starttime": "2026-04-01T15:01:12.123Z", "power": 4.111},
        ]
        original = [row.copy() for row in rows]
        points = util.order_statistic_points(rows)
        self.assertEqual(rows, original)
        self.assertEqual([p["start"].isoformat() for p in points],
                         ["2026-04-01T23:00:00+08:00", "2026-04-02T00:00:00+08:00"])
        self.assertEqual([p["state"] for p in points], [7.664, 0.001])
        self.assertEqual([p["sum"] for p in points], [7.664, 7.665])

    def test_nonfinite_energy_ignored(self):
        rows = [{"starttime": "2026-01-01 08:23:01", "power": v}
                for v in ("nan", "inf", -1, "invalid")]
        self.assertEqual(util.order_statistic_points(rows), [])

    def test_invalid_rows_ignored(self):
        rows = [None, {"starttime": "bad", "power": 3}, {"starttime": "2026-01-01 08:00:00"}]
        self.assertEqual(util.order_statistic_points(rows), [])

    def test_statistic_object_id(self):
        object_id = util.statistic_object_id("00000000-0000-4000-8000-000000000001")
        self.assertEqual(
            object_id, "00000000_0000_4000_8000_000000000001_energy"
        )


DEVICE_ID = "00000000-0000-4000-8000-000000000001"
SERIAL = "0000000000000000000000A0"


class EntityIdTests(unittest.TestCase):
    def test_slugify(self):
        self.assertEqual(util.slugify_entity_part("93 24/08-A0"), "93_24_08_a0")
        self.assertEqual(util.slugify_entity_part(""), "")

    def test_prefix_prefers_serial(self):
        self.assertEqual(util.entity_prefix(SERIAL, DEVICE_ID), "0000000000000000000000a0")
        self.assertEqual(util.entity_prefix("  " + SERIAL + " ", DEVICE_ID), "0000000000000000000000a0")

    def test_prefix_falls_back_to_device_id(self):
        self.assertEqual(util.entity_prefix(None, DEVICE_ID), "00000000_000")
        self.assertEqual(util.entity_prefix("", DEVICE_ID), "00000000_000")

    def test_entity_id_layout(self):
        prefix = util.entity_prefix(SERIAL, DEVICE_ID)
        self.assertEqual(
            util.entity_id_for("sensor", prefix, "status"),
            "sensor.0000000000000000000000a0_status",
        )
        self.assertEqual(
            util.entity_id_for("binary_sensor", prefix, "charging"),
            "binary_sensor.0000000000000000000000a0_charging",
        )

    def test_key_from_unique_id(self):
        self.assertEqual(
            util.entity_key_from_unique_id(f"{DEVICE_ID}-status", DEVICE_ID), "status"
        )
        self.assertEqual(
            util.entity_key_from_unique_id(f"{DEVICE_ID}-control-reserve_enabled", DEVICE_ID),
            "reserve_enabled",
        )

    def test_key_from_unique_id_rejects_foreign(self):
        self.assertIsNone(util.entity_key_from_unique_id("other-device-status", DEVICE_ID))
        self.assertIsNone(util.entity_key_from_unique_id(f"{DEVICE_ID}-", DEVICE_ID))
        self.assertIsNone(util.entity_key_from_unique_id("", DEVICE_ID))


if __name__ == "__main__":
    unittest.main()
