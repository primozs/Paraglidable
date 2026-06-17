# coding: utf-8

import os
import tempfile
import unittest

import numpy as np

from inc.dataset import GfsData
from inc.gfs_om_mapping import parameters_vector_all_om_names
from inc.gfs_om_reader import (
	GfsOmReadError,
	assert_required_gfs_variables_present,
	compute_bbox_crops,
	flatten_crops,
	gfs025_global_lat_lon,
	read_meteo_matrix_from_spatial_om,
)
from inc.om_spatial_writer import OmSpatialCatalogWriter


def _write_synthetic_gfs_om(path, lats, lons, om_names):
	from omfiles import OmFileWriter

	ny, nx = len(lats), len(lons)
	writer = OmFileWriter.at_path(path)
	handles = []
	for name in om_names:
		field = np.ascontiguousarray(
			(np.arange(ny * nx, dtype=np.float32).reshape(ny, nx) + hash(name) % 97),
			dtype=np.float32,
		)
		handles.append(writer.write_array(field, chunks=(ny, nx), name=name))
	root = writer.write_group('', handles)
	writer.close(root)


class TestGfsOmReader(unittest.TestCase):

	def test_compute_bbox_crops_two_lon_segments(self):
		lats, lons = gfs025_global_lat_lon()
		crops = compute_bbox_crops(lats, lons)
		self.assertEqual(len(crops), 2)

	def test_read_meteo_matrix_from_synthetic_om(self):
		lats = np.arange(45.0, 40.0, -0.5)
		lons = np.arange(0.0, 5.0, 0.5)
		om_names = parameters_vector_all_om_names()
		fd, path = tempfile.mkstemp(suffix='.om')
		os.close(fd)
		try:
			_write_synthetic_gfs_om(path, lats, lons, om_names)
			crops = [(0, len(lats), 0, len(lons))]
			_, _, stack = read_meteo_matrix_from_spatial_om(
				path, GfsData().parameters_vector_all, crops=crops, lats=lats, lons=lons
			)
			n_cells = (crops[0][1] - crops[0][0]) * (crops[0][3] - crops[0][2])
			self.assertEqual(stack.shape, (len(om_names), n_cells))
		finally:
			os.unlink(path)

	def test_flatten_crops_order(self):
		field = np.arange(12, dtype=np.float32).reshape(3, 4)
		crops = [(0, 2, 0, 2), (0, 2, 2, 4)]
		out = flatten_crops(field, crops)
		self.assertEqual(out.tolist(), [0, 1, 4, 5, 2, 3, 6, 7])

	def test_assert_required_gfs_variables_present_raises(self):
		lats = np.arange(45.0, 40.0, -0.5)
		lons = np.arange(0.0, 5.0, 0.5)
		fd, path = tempfile.mkstemp(suffix='.om')
		os.close(fd)
		try:
			_write_synthetic_gfs_om(path, lats, lons, ['temperature_2m'])
			with self.assertRaises(GfsOmReadError):
				assert_required_gfs_variables_present(path)
		finally:
			os.unlink(path)


class TestOmSpatialWriter(unittest.TestCase):

	def test_write_and_read_round_trip(self):
		from omfiles import OmFileReader
		from datetime import datetime, timezone

		with tempfile.TemporaryDirectory() as tmp:
			writer = OmSpatialCatalogWriter(tmp, domain='paraglidable_flyability')
			ref = datetime(2026, 6, 10, 6, tzinfo=timezone.utc)
			vt = datetime(2026, 6, 10, 12, tzinfo=timezone.utc)
			fly = np.ascontiguousarray(np.full((3, 4), 0.7, dtype=np.float32))
			xc = np.ascontiguousarray(np.full((3, 4), 0.3, dtype=np.float32))
			om_path = writer.write_timestep(ref, vt, {'flyability': fly, 'crossability': xc})
			writer.write_latest_json(ref, [vt], ['flyability', 'crossability'], grid_nx=4, grid_ny=3)

			with OmFileReader(om_path) as root:
				f = root.get_child_by_name('flyability').read_array((slice(None), slice(None)))
				self.assertAlmostEqual(float(f[0, 0]), 0.7, places=1)

			self.assertTrue(os.path.isfile(os.path.join(tmp, 'paraglidable_flyability', 'latest.json')))


if __name__ == '__main__':
	unittest.main()
