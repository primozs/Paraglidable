# coding: utf-8

import unittest

from inc.dataset import GfsData
from inc.gfs_om_mapping import (
	om_child_name,
	parameters_vector_all_om_names,
	required_om_children,
)


class TestGfsOmMapping(unittest.TestCase):

	def test_surface_mapping(self):
		self.assertEqual(
			om_child_name('Precipitable water'),
			'total_column_integrated_water_vapour',
		)
		self.assertEqual(om_child_name('Cloud water'), 'cloud_water')

	def test_pressure_mapping(self):
		self.assertEqual(
			om_child_name('Temperature', level_hpa=850),
			'temperature_850hPa',
		)
		self.assertEqual(
			om_child_name('Absolute vorticity', level_hpa=500),
			'absolute_vorticity_500hPa',
		)

	def test_parameters_vector_count(self):
		n_params = len(GfsData().parameters_vector_all)
		names = parameters_vector_all_om_names()
		self.assertEqual(len(names), n_params)
		self.assertEqual(len(set(names)), len(names))

	def test_required_includes_vorticity_and_cloud_water(self):
		required = required_om_children()
		self.assertIn('cloud_water', required)
		self.assertIn('absolute_vorticity_700hPa', required)
		self.assertIn('total_column_integrated_water_vapour', required)


if __name__ == '__main__':
	unittest.main()
