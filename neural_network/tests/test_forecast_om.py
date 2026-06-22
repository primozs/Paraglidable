# coding: utf-8

import datetime
import os
import tempfile
import unittest
from unittest import mock

from forecast_om import ForecastOm
from inc.grib_downloader import GribDownloadError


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

	@mock.patch('forecast_om.finalize_catalog')
	@mock.patch('forecast_om.process_forecast_day')
	@mock.patch('forecast_om.ensure_forecast_day_gribs')
	def test_grib_download_failure_finalizes_partial_days(
		self, mock_ensure_gribs, mock_process_day, mock_finalize,
	):
		mock_ensure_gribs.side_effect = [
			(['/tmp/a.grib2', '/tmp/b.grib2', '/tmp/c.grib2'], ['/tmp/a.grib2']),
			GribDownloadError('GRIB download failed: 404'),
		]
		mock_process_day.return_value = '/workspace/out.om'
		mock_finalize.return_value = {'grid_ny': 10, 'grid_nx': 20}

		with tempfile.TemporaryDirectory() as tmp:
			spatial = os.path.join(tmp, 'data_spatial')
			forecast = ForecastOm(
				'./bin/models/CLASSIFICATION_1.0.0',
				data_spatial_root=spatial,
				bbox_name='alps',
				grib_cache_dir=os.path.join(tmp, 'grib'),
			)
			forecast.last_run_marker_dir = os.path.join(tmp, 'markers')

			result = forecast.run(
				max_days=3,
				reference_time_iso_override='2026-06-22T00:00:00Z',
				run_id_override='2026062200',
			)

		self.assertEqual(len(result['written']), 1)
		self.assertEqual(mock_ensure_gribs.call_count, 2)
		mock_finalize.assert_called_once()
		processed_days = mock_finalize.call_args[0][3]
		self.assertEqual(
			processed_days,
			[datetime.date(2026, 6, 22)],
		)


if __name__ == '__main__':
	unittest.main()
