import runpy
import unittest
from pathlib import Path

import pandas as pd

weather = runpy.run_path(str(Path(__file__).resolve().parents[1] / "pipelines/02_weather_api_to_sqlite.py"))


class WeatherChecks(unittest.TestCase):
    def setUp(self):
        self.data = pd.DataFrame({
            "city": ["Dallas", "New York", "Chicago", "Seattle"],
            "temperature_f": 42.0, "windspeed_mph": 15.5, "winddirection_deg": 180, "weathercode": 2,
        })

    def test_four_valid_readings(self):
        weather["check_cities"](self.data)
        weather["check_measurements"](self.data)

    def test_missing_or_duplicate_city(self):
        with self.assertRaises(ValueError):
            weather["check_cities"](self.data.iloc[:3])
        self.data.loc[0, "city"] = "Seattle"
        with self.assertRaises(ValueError):
            weather["check_cities"](self.data)

    def test_bad_readings(self):
        for name, value in (("temperature_f", float("nan")), ("weathercode", 110),
                            ("winddirection_deg", 450), ("windspeed_mph", -1)):
            with self.subTest(name=name), self.assertRaises(ValueError):
                weather["check_measurements"](self.data.assign(**{name: value}))


if __name__ == "__main__":
    unittest.main()
