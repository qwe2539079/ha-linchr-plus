"""HA 环境下验证电量读数与累计统计的边界。"""
from importlib.util import find_spec
import unittest


@unittest.skipUnless(find_spec("homeassistant"), "requires Home Assistant")
class EnergyStatisticsTests(unittest.TestCase):
    def test_readouts_remain_compatible_with_legacy_series(self):
        from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
        from custom_components.linchr.sensor import SENSORS

        by_key = {sensor.key: sensor for sensor in SENSORS}
        for key in (
            "session_energy",
            "period_energy",
            "period_average",
            "week_energy",
            "last_session_energy",
        ):
            with self.subTest(key=key):
                sensor = by_key[key]
                self.assertEqual(sensor.native_unit_of_measurement, "kWh")
                self.assertIsNone(sensor.device_class)
                self.assertEqual(sensor.state_class, SensorStateClass.MEASUREMENT)

        lifetime = by_key["lifetime_energy"]
        self.assertEqual(lifetime.device_class, SensorDeviceClass.ENERGY)
        self.assertEqual(lifetime.state_class, SensorStateClass.TOTAL)
