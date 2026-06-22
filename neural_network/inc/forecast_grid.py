# coding: utf-8

"""Map flat forecast cell vectors back to 2D grids (GFS crop layout)."""

from typing import List, Sequence, Tuple

import numpy as np


def wgs84_lon_deg(lon: float) -> float:
	"""Normalize longitude to WGS84 [-180, 180] for map-client grid metadata."""
	x = lon % 360.0
	return x - 360.0 if x > 180.0 else x


def merged_grid_shape(crops: Sequence[Tuple[int, int, int, int]]) -> Tuple[int, int]:
	"""Height and width of the horizontally merged crop grid."""
	if not crops:
		raise ValueError('crops must not be empty')
	lat_start, lat_end = crops[0][0], crops[0][1]
	ny = lat_end - lat_start
	nx = sum(c[3] - c[2] for c in crops)
	return ny, nx


def build_forecast_cell_line_map(crops: Sequence[Tuple[int, int, int, int]]):
	"""Map (ilat, ilon) on the native GFS grid to flat row index (matches forecast.py)."""
	mapping = {}
	line = 0
	for crop in crops:
		for ilat in range(crop[0], crop[1]):
			for ilon in range(crop[2], crop[3]):
				mapping[(ilat, ilon)] = line
				line += 1
	return mapping


def flat_length(crops: Sequence[Tuple[int, int, int, int]]) -> int:
	return sum((c[1] - c[0]) * (c[3] - c[2]) for c in crops)


def reshape_flat_to_merged_grid(
	flat_values: np.ndarray,
	crops: Sequence[Tuple[int, int, int, int]],
	fill=np.nan,
) -> np.ndarray:
	"""
	Reshape flat cell vector (same order as GribReader crops) to (ny, nx) merged grid.

	Lon segments are concatenated left-to-right in crop order (west segment first).
	"""
	ny, nx = merged_grid_shape(crops)
	grid = np.full((ny, nx), fill, dtype=np.float32)
	if flat_values.shape[0] != flat_length(crops):
		raise ValueError(
			'flat_values length %d != expected %d'
			% (flat_values.shape[0], flat_length(crops))
		)

	p = 0
	lat_start, lat_end = crops[0][0], crops[0][1]
	x_offset = 0
	for crop in crops:
		lon_start, lon_end = crop[2], crop[3]
		seg_nx = lon_end - lon_start
		for ilat in range(lat_start, lat_end):
			row = ilat - lat_start
			grid[row, x_offset:x_offset + seg_nx] = flat_values[p:p + seg_nx]
			p += seg_nx
		x_offset += seg_nx

	return grid


def merged_grid_latitudes(lats: np.ndarray, crops: Sequence[Tuple[int, int, int, int]]) -> np.ndarray:
	lat_start, lat_end = crops[0][0], crops[0][1]
	return lats[lat_start:lat_end]


def merged_grid_longitudes(lons: np.ndarray, crops: Sequence[Tuple[int, int, int, int]]) -> np.ndarray:
	parts = [lons[c[2]:c[3]] for c in crops]
	return np.concatenate(parts)
