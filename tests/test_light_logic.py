import sys, unittest
from datetime import datetime, time
from importlib.util import module_from_spec, spec_from_file_location

spec = spec_from_file_location("light_logic", "custom_components/aquaterra_pilot/light_logic.py")
m = module_from_spec(spec); sys.modules["light_logic"] = m; spec.loader.exec_module(m)

D = lambda h, mi=0: datetime(2026, 12, 14, h, mi)
ON, OFF = time(8), time(16)


class T(unittest.TestCase):
    def test_before_and_after(self):
        self.assertEqual(m.evaluate(D(7, 59), ON, OFF).phase, "off")
        self.assertEqual(m.evaluate(D(16), ON, OFF).phase, "off")

    def test_sunrise(self):
        s = m.evaluate(D(8, 30), ON, OFF)
        self.assertEqual(s.phase, "sunrise"); self.assertAlmostEqual(s.progress, 0.5)

    def test_day(self):
        self.assertEqual(m.evaluate(D(12), ON, OFF).phase, "day")

    def test_sunset(self):
        s = m.evaluate(D(15, 30), ON, OFF)
        self.assertEqual(s.phase, "sunset"); self.assertAlmostEqual(s.progress, 0.5)

    def test_short_window_halves_ramps(self):
        self.assertEqual(m.evaluate(D(8, 20), ON, time(9)).phase, "sunrise")
        self.assertEqual(m.evaluate(D(8, 40), ON, time(9)).phase, "sunset")

    def test_midnight_window(self):
        self.assertEqual(m.evaluate(D(23), time(20), time(2)).phase, "day")
        self.assertEqual(m.evaluate(D(0, 30), time(20), time(2)).phase, "day")
        self.assertEqual(m.evaluate(D(12), time(20), time(2)).phase, "off")

    def test_wave_stage(self):
        self.assertEqual([m.wave_stage(p) for p in (0, .34, .7, 1)], [0, 1, 2, 2])


if __name__ == "__main__":
    unittest.main()
