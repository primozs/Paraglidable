# coding: utf-8

import json
import os
import tempfile
import unittest
from datetime import date, datetime, timezone

import numpy as np

from inc.forecast_grid import (
	build_forecast_cell_line_map,
	flat_length,
	merged_grid_shape,
	reshape_flat_to_merged_grid,
	wgs84_lon_deg,
)
from inc.forecast_om_core import (
	extract_all_channels,
	extract_minimal_channels,
	finalize_catalog,
	flat_channels_to_merged_grids,
	meteo_params_with_hours,
)
from inc.paraglidable_spatial_variables import SPATIAL_OUTPUT_VARIABLES


class TestForecastGrid(unittest.TestCase):

	def test_reshape_round_trip_order(self):
		crops = [(10, 12, 0, 3), (10, 12, 100, 102)]
		n = flat_length(crops)
		flat = np.arange(n, dtype=np.float32)
		grid = reshape_flat_to_merged_grid(flat, crops)
		self.assertEqual(grid.shape, merged_grid_shape(crops))
		# first cell
		self.assertEqual(float(grid[0, 0]), 0.0)
		# first cell of second lon segment on row 0 (flat index 6)
		self.assertEqual(float(grid[0, 3]), 6.0)

	def test_cell_line_map_matches_flat_order(self):
		crops = [(1, 3, 10, 12)]
		mapping = build_forecast_cell_line_map(crops)
		self.assertEqual(mapping[(1, 10)], 0)
		self.assertEqual(mapping[(2, 11)], 3)


class TestForecastOmCore(unittest.TestCase):

	def test_extract_minimal_channels(self):
		n = 4
		cells = [
			np.linspace(0, 1, n * 5, dtype=np.float32).reshape(n, 1, 5),
			np.linspace(0, 0.5, n * 5, dtype=np.float32).reshape(n, 1, 5),
		]
		ch = extract_minimal_channels(cells)
		self.assertEqual(ch['flyability'].shape, (n,))
		self.assertEqual(ch['crossability'].shape, (n,))

	def test_wgs84_lon_normalizes_360_to_180(self):
		self.assertAlmostEqual(wgs84_lon_deg(349.5), -10.5)
		self.assertAlmostEqual(wgs84_lon_deg(-10.55), -10.55)
		self.assertAlmostEqual(wgs84_lon_deg(180.0), 180.0)

	def test_flat_to_merged_grids_south_first_rows(self):
		crops = [(0, 2, 0, 2)]
		channels = {
			'flyability': np.array([0.1, 0.2, 0.3, 0.4], dtype=np.float32),
			'crossability': np.array([0.5, 0.5, 0.5, 0.5], dtype=np.float32),
		}
		grids = flat_channels_to_merged_grids(channels, crops)
		self.assertEqual(grids['flyability'].shape, (2, 2))
		# GFS north-first flat order: row0=north (0.1,0.2), row1=south (0.3,0.4)
		# After flipud row0=south
		self.assertAlmostEqual(float(grids['flyability'][0, 0]), 0.3)
		self.assertAlmostEqual(float(grids['flyability'][0, 1]), 0.4)
		self.assertAlmostEqual(float(grids['flyability'][1, 0]), 0.1)
		self.assertAlmostEqual(float(grids['flyability'][1, 1]), 0.2)

	def test_extract_all_channels_count_and_order(self):
		n = 3
		cells = [
			np.arange(n * 5, dtype=np.float32).reshape(n, 1, 5),
			np.linspace(0, 1, n * 5, dtype=np.float32).reshape(n, 1, 5),
			np.linspace(0, 2, n * 5, dtype=np.float32).reshape(n, 1, 5),
			np.linspace(0, 3, n * 5, dtype=np.float32).reshape(n, 1, 5),
		]
		n_params = len(meteo_params_with_hours())
		meteo = np.arange(n * n_params, dtype=np.float32).reshape(n, n_params)
		ch = extract_all_channels(cells, meteo)
		self.assertEqual(list(ch.keys()), SPATIAL_OUTPUT_VARIABLES)
		self.assertEqual(len(ch), 28)
		self.assertEqual(ch['flyability_1000hPa'].shape, (n,))
		self.assertAlmostEqual(float(ch['crossability'][0]), float(cells[1][0, 0, :5].mean()))
		self.assertEqual(float(ch['attractiveness'][0]), 0.0)

	def test_finalize_catalog_writes_wgs84_lon_min(self):
		with tempfile.TemporaryDirectory() as tmp:
			crops = [(0, 2, 0, 2)]
			lats = np.array([42.0, 41.0, 40.0], dtype=np.float32)
			lons = np.array([349.5, 349.75, 350.0, 350.25], dtype=np.float32)
			ref = datetime(2026, 6, 17, 6, tzinfo=timezone.utc)
			finalize_catalog(
				tmp,
				'paraglidable_flyability',
				ref,
				[date(2026, 6, 21)],
				crops,
				lats,
				lons,
			)
			with open(
				os.path.join(tmp, 'paraglidable_flyability', 'latest.json'),
				encoding='utf-8',
			) as fin:
				payload = json.load(fin)
			self.assertAlmostEqual(payload['grid_lon_min'], -10.5)
			self.assertAlmostEqual(payload['grid_lat_min'], 41.0)


if __name__ == '__main__':
	unittest.main()
