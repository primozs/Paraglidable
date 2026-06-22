# coding: utf-8

import datetime
import unittest
from unittest import mock

from inc.grib_downloader import (
	build_filter_url,
	bbox_filter_bounds,
	forecast_day_grib_paths,
	forecast_day_grib_plan,
	forecast_hours_for_day,
	get_latest_gfs_run_ids,
	is_gfs_run_available,
	reference_time_iso,
	resolve_latest_gfs_reference_time,
)
from inc.paraglidable_bbox import ALPS_MAX_LAT, ALPS_MIN_LON, MAX_LAT, MIN_LON


class TestGribDownloader(unittest.TestCase):

	def test_bbox_filter_bounds_full(self):
		left, right, top, bottom = bbox_filter_bounds('full')
		self.assertAlmostEqual(left, MIN_LON)
		self.assertAlmostEqual(top, MAX_LAT)

	def test_bbox_filter_bounds_alps(self):
		left, right, top, bottom = bbox_filter_bounds('alps')
		self.assertAlmostEqual(left, ALPS_MIN_LON)

	def test_build_filter_url_contains_bbox_and_vars(self):
		url = build_filter_url('2024061006', 12, 'full')
		self.assertIn('leftlon=', url)
		self.assertIn('var_ABSV=on', url)
		self.assertIn('var_CWAT=on', url)
		self.assertIn('f012', url)

	def test_reference_time_iso(self):
		self.assertEqual(reference_time_iso('2024061006'), '2024-06-10T06:00:00Z')

	def test_forecast_hours_for_day(self):
		ref = datetime.datetime(2024, 6, 10, 6, tzinfo=datetime.timezone.utc)
		hours = forecast_hours_for_day(ref, datetime.date(2024, 6, 10))
		self.assertEqual(hours, [0, 6, 12])

	def test_forecast_day_grib_plan_paths(self):
		ref = datetime.datetime(2024, 6, 10, 6, tzinfo=datetime.timezone.utc)
		plan = forecast_day_grib_plan('/tmp/grib', '2024061006', ref, datetime.date(2024, 6, 10), 'alps')
		self.assertEqual(len(plan), 3)
		self.assertTrue(plan[0][0].endswith('.grib2'))

	def test_forecast_day_grib_plan_partial_on_afternoon_run(self):
		ref = datetime.datetime(2024, 6, 10, 18, tzinfo=datetime.timezone.utc)
		plan = forecast_day_grib_plan('/tmp/grib', '2024061018', ref, datetime.date(2024, 6, 10), 'alps')
		self.assertEqual(len(plan), 1)
		self.assertEqual(plan[0][2], 0)

	def test_forecast_day_grib_paths_always_three(self):
		paths = forecast_day_grib_paths('/tmp/grib', datetime.date(2024, 6, 10))
		self.assertEqual(len(paths), 3)
		self.assertEqual(paths[0], '/tmp/grib/2024-06-10-06.grib2')
		self.assertEqual(paths[2], '/tmp/grib/2024-06-10-18.grib2')

	@mock.patch('inc.grib_downloader.requests.head')
	def test_is_gfs_run_available(self, mock_head):
		mock_head.return_value.status_code = 200
		self.assertTrue(is_gfs_run_available('2024061012'))
		mock_head.return_value.status_code = 404
		self.assertFalse(is_gfs_run_available('2024061018'))

	@mock.patch('inc.grib_downloader.is_gfs_run_available')
	@mock.patch('inc.grib_downloader.get_latest_gfs_run_ids')
	def test_resolve_latest_skips_unpublished_run(self, mock_runs, mock_available):
		mock_runs.return_value = ['2026062118', '2026062112', '2026062106']
		mock_available.side_effect = lambda run_id: run_id == '2026062112'
		iso, ref = resolve_latest_gfs_reference_time()
		self.assertEqual(iso, '2026-06-21T12:00:00Z')
		self.assertEqual(ref.hour, 12)


if __name__ == '__main__':
	unittest.main()
