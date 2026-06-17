# coding: utf-8

import datetime
import unittest

from inc.grib_downloader import (
	build_filter_url,
	bbox_filter_bounds,
	forecast_day_grib_plan,
	forecast_hours_for_day,
	reference_time_iso,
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


if __name__ == '__main__':
	unittest.main()
