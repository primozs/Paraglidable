# coding: utf-8

import datetime
import os
from typing import Dict, List, Literal, Optional, Sequence, Tuple

import numpy as np

from inc.dataset import GfsData
from inc.forecast_grid import (
	merged_grid_longitudes,
	merged_grid_latitudes,
	merged_grid_shape,
	reshape_flat_to_merged_grid,
	wgs84_lon_deg,
)
from inc.grib_downloader import GribDownloadError
from inc.paraglidable_spatial_variables import (
	MINIMAL_SPATIAL_VARIABLES,
	SPATIAL_OUTPUT_VARIABLES,
)

OutputMode = Literal['minimal', 'full']
LEVELS_600 = ('1000hPa', '900hPa', '800hPa', '700hPa', '600hPa')


def meteo_params_with_hours():
	gfs = GfsData()
	return [(hour,) + param for hour in (6, 12, 18) for param in gfs.parameters_vector_all]


def _indices_at_hour(meteo_params, target_params, hour=12):
	indices = []
	for target in target_params:
		key = (hour,) + target
		try:
			indices.append(meteo_params.index(key))
		except ValueError as exc:
			raise GribDownloadError('Meteo param not found: %s' % (key,)) from exc
	return indices


def extract_minimal_channels(cells_forecasts) -> Dict[str, np.ndarray]:
	"""Mean flyability (5 altitudes) and crossability per flat cell."""
	fly = cells_forecasts[0][:, 0, :5].mean(axis=1).astype(np.float32)
	xc = cells_forecasts[1][:, 0, :5].mean(axis=1).astype(np.float32)
	return {'flyability': fly, 'crossability': xc}


def extract_all_channels(cells_forecasts, meteo_matrix, meteo_params=None) -> Dict[str, np.ndarray]:
	"""All 28 spatial channels matching predict.py / tiler export order."""
	gfs = GfsData()
	if meteo_params is None:
		meteo_params = meteo_params_with_hours()

	geopotential_indices = _indices_at_hour(meteo_params, gfs.parameters_geopotential_height, 12)
	wind_indices = _indices_at_hour(meteo_params, gfs.parameters_wind, 12)

	channels = {}
	for i, level in enumerate(LEVELS_600):
		channels['geopotential_height_%s' % level] = meteo_matrix[:, geopotential_indices[i]].astype(np.float32)
		channels['flyability_%s' % level] = cells_forecasts[0][:, 0, i].astype(np.float32)
		channels['wind_flyability_%s' % level] = cells_forecasts[2][:, 0, i].astype(np.float32)

	channels['crossability'] = cells_forecasts[1][:, 0, :5].mean(axis=1).astype(np.float32)
	channels['humidity_flyability'] = cells_forecasts[3][:, 0, :5].mean(axis=1).astype(np.float32)
	channels['attractiveness'] = np.zeros(meteo_matrix.shape[0], dtype=np.float32)

	for i, level in enumerate(LEVELS_600):
		channels['wind_u_%s_12h' % level] = meteo_matrix[:, wind_indices[2 * i]].astype(np.float32)
		channels['wind_v_%s_12h' % level] = meteo_matrix[:, wind_indices[2 * i + 1]].astype(np.float32)

	return {name: channels[name] for name in SPATIAL_OUTPUT_VARIABLES}


def extract_channels(
	cells_forecasts,
	meteo_matrix,
	output_mode: OutputMode = 'minimal',
	meteo_params=None,
) -> Dict[str, np.ndarray]:
	if output_mode == 'full':
		return extract_all_channels(cells_forecasts, meteo_matrix, meteo_params=meteo_params)
	return extract_minimal_channels(cells_forecasts)


def spatial_variables_for_mode(output_mode: OutputMode) -> List[str]:
	return SPATIAL_OUTPUT_VARIABLES if output_mode == 'full' else MINIMAL_SPATIAL_VARIABLES


def run_cells_inference(models_directory: str, meteo_matrix: np.ndarray):
	from inc.model import ModelType, ProblemFormulation
	from inc.predict import Predict

	predict = Predict(models_directory, ModelType.CELLS, ProblemFormulation.CLASSIFICATION)
	predict.set_meteo_data(meteo_matrix, GfsData().parameters_vector_all)
	predict.set_trained_cells()
	predict.trainedModel.load_all_weights()
	predict.set_prediction_population()
	NN_X = predict.get_X(range(meteo_matrix.shape[0]))
	return predict.trainedModel.model.predict(NN_X)


def flat_channels_to_merged_grids(
	channels: Dict[str, np.ndarray],
	crops: Sequence[Tuple[int, int, int, int]],
) -> Dict[str, np.ndarray]:
	"""Reshape flat vectors to (ny, nx) with row 0 = southern edge (WML contract)."""
	return {
		name: np.flipud(reshape_flat_to_merged_grid(values, crops))
		for name, values in channels.items()
	}


def process_forecast_day(
	models_directory: str,
	data_spatial_root: str,
	out_domain: str,
	reference_time: datetime.datetime,
	forecast_day: datetime.date,
	crops: Sequence[Tuple[int, int, int, int]],
	grib_paths: Sequence[str],
	output_mode: OutputMode = 'minimal',
) -> Optional[str]:
	"""
	Read bbox GRIB, infer, write one paraglidable_flyability spatial timestep.

	Returns written OM path, or None if skipped (missing/invalid GRIB).
	"""
	for path in grib_paths:
		if not os.path.isfile(path) or os.path.getsize(path) < 5000:
			return None

	from inc.forecast_data import ForecastData

	lats, lons, meteo_matrix = ForecastData.readWeatherData(list(grib_paths), crops)
	if meteo_matrix is None or meteo_matrix.size == 0:
		return None
	cells_forecasts = run_cells_inference(models_directory, meteo_matrix)
	channels = extract_channels(
		cells_forecasts,
		meteo_matrix,
		output_mode=output_mode,
		meteo_params=meteo_params_with_hours(),
	)
	grids = flat_channels_to_merged_grids(channels, crops)

	valid_time = datetime.datetime(
		forecast_day.year, forecast_day.month, forecast_day.day, 12, 0,
		tzinfo=datetime.timezone.utc,
	)
	from inc.om_spatial_writer import OmSpatialCatalogWriter

	writer = OmSpatialCatalogWriter(data_spatial_root, domain=out_domain)
	return writer.write_timestep(reference_time, valid_time, grids)


def finalize_catalog(
	data_spatial_root: str,
	out_domain: str,
	reference_time: datetime.datetime,
	forecast_days: Sequence[datetime.date],
	crops: Sequence[Tuple[int, int, int, int]],
	lats: np.ndarray,
	lons: np.ndarray,
	output_mode: OutputMode = 'minimal',
):
	from inc.om_spatial_writer import OmSpatialCatalogWriter

	writer = OmSpatialCatalogWriter(data_spatial_root, domain=out_domain)
	valid_times = [
		datetime.datetime(d.year, d.month, d.day, 12, tzinfo=datetime.timezone.utc)
		for d in forecast_days
	]
	ny, nx = merged_grid_shape(crops)
	latitudes = merged_grid_latitudes(lats, crops)
	longitudes = merged_grid_longitudes(lons, crops)
	writer.write_latest_json(
		reference_time,
		valid_times,
		spatial_variables_for_mode(output_mode),
		grid_nx=nx,
		grid_ny=ny,
		temporal_resolution_seconds=86400,
		grid_lat_min=float(latitudes[-1]),
		grid_lon_min=wgs84_lon_deg(float(longitudes[0])),
	)
	lon_min = wgs84_lon_deg(float(merged_grid_longitudes(lons, crops)[0]))
	lon_max = wgs84_lon_deg(float(merged_grid_longitudes(lons, crops)[-1]))
	return {
		'grid_ny': ny,
		'grid_nx': nx,
		'lat_min': float(merged_grid_latitudes(lats, crops)[-1]),
		'lat_max': float(merged_grid_latitudes(lats, crops)[0]),
		'lon_min': lon_min,
		'lon_max': lon_max,
	}
