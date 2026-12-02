import importlib.util
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

scripts = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(scripts))
spec = importlib.util.spec_from_file_location('observed_caiso', scripts/'25_analyze_observed_caiso.py')
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


def fixture():
    index = pd.date_range('2024-01-01T01:00Z', periods=180, freq='h')
    result = pd.DataFrame(index=index)
    result['year'] = index.year
    result['month'] = index.month
    result['hour'] = index.hour
    for column in ['effective_solar_cf','effective_wind_cf','combined_cf']:
        result[column] = .3
    result['demand_mw_adjusted'] = 1.
    result['net_load_mw'] = .7
    return result


class ObservedCaisoTests(unittest.TestCase):
    def test_duration_strict_and_missing_break(self):
        frame = fixture()
        cols = ['effective_solar_cf','effective_wind_cf','combined_cf']
        frame.loc[frame.index[10:34],cols] = .1
        frame.loc[frame.index[50:75],cols] = .1
        frame.loc[frame.index[140:170],cols] = .1
        frame.loc[frame.index[155],cols] = np.nan
        _, _, rows = study.classify(frame)[study.RULES[0]]
        self.assertEqual([row['hours'] for row in rows],[25])
        self.assertEqual(rows[0]['start_utc'],frame.index[49])

    def test_48_hour_window_support(self):
        frame = fixture()
        frame.loc[frame.index[61:109],'combined_cf'] = .055
        frame.loc[frame.index[60],'combined_cf'] = np.nan
        _, support, rows = study.classify(frame)[study.RULES[1]]
        self.assertEqual([row['hours'] for row in rows],[48])
        self.assertFalse(support[60])
        self.assertTrue(rows[0]['incomplete_context'])

    def test_controls_are_matched_to_local_hour(self):
        frame = fixture()
        target = np.arange(len(frame)) == 0
        values = pd.Series(frame.hour.astype(float),index=frame.index)
        values.iloc[0] += 10
        comparison = study.matched_comparison(frame,target,np.ones(len(frame),dtype=bool),values)
        self.assertEqual(comparison['matched_hours'],1)
        self.assertAlmostEqual(comparison['difference'],10.)


if __name__=='__main__':
    unittest.main()
