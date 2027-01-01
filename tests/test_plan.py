from pathlib import Path
import unittest
import numpy as np
from streamlit.testing.v1 import AppTest
from energy.model import solve, example


class Plan(unittest.TestCase):
    def test_balance(self):
        x = solve(example(), 10, 4, .9)
        np.testing.assert_allclose(x.grid_kwh+x.solar_kwh+x.discharge_kwh,
            x.load_kwh+x.charge_kwh+x.unused_solar_kwh, atol=1e-6)
        np.testing.assert_allclose(np.diff(np.r_[5,x.stored_kwh]),
            x.charge_kwh*np.sqrt(.9)-x.discharge_kwh/np.sqrt(.9), atol=1e-6)
        self.assertAlmostEqual(x.stored_kwh.iloc[-1], 5)
        self.assertLess((x.charge_kwh*x.discharge_kwh).abs().max(), 1e-6)
        self.assertLess(x.grid_kwh @ x.price_eur_kwh, x.base_kwh @ x.price_eur_kwh)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            solve(example().head(), 10, 4, .9)

    def test_dashboard(self):
        ui = AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"), default_timeout=30).run()
        print([x.value for x in ui.metric])
        self.assertEqual(len(ui.metric), 3)
        ui.slider[0].set_value(15).run()
        self.assertFalse(ui.exception)

    def test_comparison(self):
        ui = AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"), default_timeout=30).run()
        ui.button[0].click().run()
        self.assertFalse(ui.exception)
        self.assertEqual(ui.dataframe[0].value["Savings"].tolist(), ["€1.75","€2.89","€3.57"])

    def test_profiles(self):
        for field, value in [("solar_kwh",-1),("load_kwh",-1),("price_eur_kwh",np.nan)]:
            data = example()
            data.loc[0,field] = value
            with self.assertRaises(ValueError):
                solve(data,10,4,.9)
