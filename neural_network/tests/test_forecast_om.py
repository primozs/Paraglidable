# coding: utf-8

import os
import tempfile
import unittest

from forecast_om import ForecastOm


class TestForecastOm(unittest.TestCase):

	def test_freshness_guard_skips_duplicate_reference_time(self):
		with tempfile.TemporaryDirectory() as tmp:
			spatial = os.path.join(tmp, 'data_spatial')
			marker_dir = os.path.join(tmp, 'markers')
			forecast = ForecastOm(
				'./bin/models/CLASSIFICATION_1.0.0',
				data_spatial_root=spatial,
				bbox_name='alps',
				grib_cache_dir=os.path.join(tmp, 'grib'),
			)
			forecast.last_run_marker_dir = marker_dir
			forecast._mark_processed('2026-06-10T06:00:00Z')

			result = forecast.run(
				max_days=1,
				dry_run=True,
				reference_time_iso_override='2026-06-10T06:00:00Z',
				run_id_override='2026061006',
			)
			self.assertTrue(result['skipped'])


if __name__ == '__main__':
	unittest.main()
