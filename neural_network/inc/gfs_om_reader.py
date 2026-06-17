# coding: utf-8

import json
import os
from datetime import datetime
from typing import List, Sequence, Tuple

import numpy as np

from inc.gfs_om_mapping import required_om_children
from inc.paraglidable_bbox import MAX_LAT, MAX_LON, MIN_LAT, MIN_LON
try:
	from omfiles import OmFileReader
except ImportError as exc:
	raise ImportError(
		'omfiles is required for GFS OM input. '
		'Install: pip install -r neural_network/requirements-openmeteo.txt'
	) from exc


class GfsOmReadError(Exception):
	pass


def gfs025_global_lat_lon():
	"""Standard NOAA GFS 0.25° global grid (north-to-south lat, 0–360° lon)."""
	lats = np.arange(90.0, -90.25, -0.25, dtype=np.float64)
	lons = np.arange(0.0, 360.0, 0.25, dtype=np.float64)
	return lats, lons


def _lon_segments_0_360(min_lon: float, max_lon: float) -> List[Tuple[float, float]]:
	"""Lon intervals on 0–360° axis covering [min_lon, max_lon] in geographic coords."""
	min_g = min_lon + 360.0 if min_lon < 0 else min_lon
	max_g = max_lon + 360.0 if max_lon < 0 else max_lon
	if min_g <= max_g:
		return [(min_g, max_g)]
	return [(min_g, 360.0), (0.0, max_g)]


def compute_bbox_crops(
	lats: np.ndarray,
	lons: np.ndarray,
	min_lat: float = MIN_LAT,
	max_lat: float = MAX_LAT,
	min_lon: float = MIN_LON,
	max_lon: float = MAX_LON,
) -> List[Tuple[int, int, int, int]]:
	"""
	Return (lat_start, lat_end, lon_start, lon_end) slices matching legacy GRIB crops.

	lons must be the native storage axis (0–360 for GFS global).
	"""
	lat_idx = np.where((lats >= min_lat) & (lats <= max_lat))[0]
	if lat_idx.size == 0:
		raise GfsOmReadError('bbox lat range [%.3f, %.3f] outside grid' % (min_lat, max_lat))
	lat_start, lat_end = int(lat_idx[0]), int(lat_idx[-1]) + 1

	crops = []
	for seg_min, seg_max in _lon_segments_0_360(min_lon, max_lon):
		lon_idx = np.where((lons >= seg_min) & (lons <= seg_max))[0]
		if lon_idx.size == 0:
			continue
		crops.append((lat_start, lat_end, int(lon_idx[0]), int(lon_idx[-1]) + 1))

	if not crops:
		raise GfsOmReadError('bbox lon range [%.3f, %.3f] outside grid' % (min_lon, max_lon))
	return crops


def flatten_crops(field: np.ndarray, crops: Sequence[Tuple[int, int, int, int]]) -> np.ndarray:
	"""Extract and concatenate crop rectangles in legacy GRIB row order."""
	parts = []
	for lat_start, lat_end, lon_start, lon_end in crops:
		parts.append(field[lat_start:lat_end, lon_start:lon_end].reshape(-1))
	return np.concatenate(parts)


def read_spatial_field(om_path: str, child_name: str) -> np.ndarray:
	if not os.path.isfile(om_path):
		raise GfsOmReadError('Missing spatial OM: %s' % om_path)
	with OmFileReader(om_path) as root:
		try:
			child = root.get_child_by_name(child_name)
		except Exception as exc:
			raise GfsOmReadError('Variable %s missing in %s' % (child_name, om_path)) from exc
		data = child.read_array((slice(None), slice(None)))
	return np.asarray(data, dtype=np.float64)


def read_meteo_matrix_from_spatial_om(
	om_path: str,
	parameters_vector,
	crops=None,
	lats=None,
	lons=None,
):
	"""
	Build meteo_matrix with shape (n_cells, n_params) matching GribReader.get_values_array output.

	Returns (lats, lons, matrix_transposed) where matrix_transposed has shape (n_params, n_cells)
	for compatibility with ForecastData.get_meteo_array_of_day stacking — caller transposes as needed.
	"""
	if lats is None or lons is None:
		lats, lons = gfs025_global_lat_lon()
	if crops is None:
		crops = compute_bbox_crops(lats, lons)

	from inc.gfs_om_mapping import om_child_names_for_parameters_vector

	om_names = om_child_names_for_parameters_vector(parameters_vector)
	stacks = []
	missing = []

	for om_name in om_names:
		try:
			field = read_spatial_field(om_path, om_name)
		except GfsOmReadError:
			missing.append(om_name)
			continue
		if field.shape != (len(lats), len(lons)):
			raise GfsOmReadError(
				'Grid shape mismatch for %s: got %s, expected (%d, %d)'
				% (om_name, field.shape, len(lats), len(lons))
			)
		stacks.append(flatten_crops(field, crops))

	if missing:
		raise GfsOmReadError('Required OM variables missing: %s' % ', '.join(missing))

	if len(stacks) != len(om_names):
		raise GfsOmReadError('Incomplete OM read (%d/%d variables)' % (len(stacks), len(om_names)))

	return lats, lons, np.stack(stacks)


def read_weather_from_spatial_om(meteo_om_paths, parameters_vector, crops=None):
	"""
	Read one or more spatial OM timesteps (e.g. 06/12/18 UTC) and return meteo_matrix
	with shape (n_cells, n_params * n_hours) after horizontal concat of hours — same
	layout as ForecastData.readWeatherData after transpose.
	"""
	hour_stacks = []
	lats = lons = None

	for om_path in meteo_om_paths:
		lats, lons, stack = read_meteo_matrix_from_spatial_om(
			om_path, parameters_vector, crops=crops, lats=lats, lons=lons
		)
		hour_stacks.append(stack)

	if not hour_stacks:
		raise GfsOmReadError('No meteo OM paths provided')

	combined = np.concatenate(hour_stacks, axis=0)
	meteo_matrix = combined.transpose()
	return lats, lons, meteo_matrix


def load_latest_catalog(data_spatial_root: str, domain: str = 'gfs_global') -> dict:
	path = os.path.join(data_spatial_root, domain, 'latest.json')
	if not os.path.isfile(path):
		raise GfsOmReadError('Missing spatial catalog: %s' % path)
	with open(path, 'r', encoding='utf-8') as fin:
		return json.load(fin)


def gfs_spatial_om_path(data_spatial_root, domain, reference_time, valid_time):
	"""
	Build path to one gfs_global spatial timestep OM file.

	reference_time / valid_time: datetime (UTC-aware) matching Open-Meteo run layout.
	"""
	if isinstance(reference_time, str):
		reference_time = datetime.fromisoformat(reference_time.replace('Z', '+00:00'))
	if isinstance(valid_time, str):
		valid_time = datetime.fromisoformat(valid_time.replace('Z', '+00:00'))
	run_dir = os.path.join(
		data_spatial_root,
		domain,
		reference_time.strftime('%Y/%m/%d/%H%M') + 'Z',
	)
	fname = valid_time.strftime('%Y_%m_%d_%H%M') + '.om'
	return os.path.join(run_dir, fname)


def assert_required_gfs_variables_present(om_path: str):
	"""Fail loudly if any required gfs_global spatial child is missing."""
	required = required_om_children()
	present = []
	missing = []
	with OmFileReader(om_path) as root:
		for name in required:
			try:
				root.get_child_by_name(name)
				present.append(name)
			except Exception:
				missing.append(name)
	if missing:
		raise GfsOmReadError(
			'gfs_global spatial OM missing %d/%d required variables: %s'
			% (len(missing), len(required), ', '.join(missing[:8]))
		)
