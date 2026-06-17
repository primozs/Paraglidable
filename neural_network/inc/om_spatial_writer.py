# coding: utf-8

import json
import os
from datetime import datetime, timezone
from typing import Dict, Iterable, List, Optional

import numpy as np

try:
	from omfiles import OmFileWriter
except ImportError as exc:
	raise ImportError(
		'omfiles is required for OM output. '
		'Install: pip install -r neural_network/requirements-openmeteo.txt'
	) from exc


class OmSpatialCatalogWriter:
	"""Write paraglidable_flyability spatial catalog timesteps and latest.json."""

	def __init__(self, data_spatial_root: str, domain: str = 'paraglidable_flyability'):
		self.data_spatial_root = data_spatial_root
		self.domain = domain
		self.domain_dir = os.path.join(data_spatial_root, domain)
		os.makedirs(self.domain_dir, exist_ok=True)

	@staticmethod
	def _run_directory(reference_time: datetime) -> str:
		return reference_time.strftime('%Y/%m/%d/%H%M') + 'Z'

	@staticmethod
	def _valid_time_filename(valid_time: datetime) -> str:
		return valid_time.strftime('%Y_%m_%d_%H%M') + '.om'

	def write_timestep(
		self,
		reference_time: datetime,
		valid_time: datetime,
		variables: Dict[str, np.ndarray],
	) -> str:
		"""Write one multi-variable spatial .om file. Arrays must be (ny, nx) float32 contiguous."""
		if not variables:
			raise ValueError('No variables to write')

		shapes = {name: arr.shape for name, arr in variables.items()}
		first_shape = next(iter(shapes.values()))
		for name, shape in shapes.items():
			if shape != first_shape:
				raise ValueError('Shape mismatch for %s: %s vs %s' % (name, shape, first_shape))

		run_dir = os.path.join(self.domain_dir, self._run_directory(reference_time))
		os.makedirs(run_dir, exist_ok=True)
		out_path = os.path.join(run_dir, self._valid_time_filename(valid_time))

		writer = OmFileWriter.at_path(out_path)
		handles = []
		for name, data in variables.items():
			arr = np.ascontiguousarray(data, dtype=np.float32)
			# scale_factor 20 preserves 0–1 flyability/crossability (omfiles integer storage)
			scale = 20.0 if name in ('flyability', 'crossability') or name.startswith('flyability_') or name.startswith('wind_flyability_') or name == 'humidity_flyability' else 1.0
			handles.append(
				writer.write_array(arr, chunks=arr.shape, name=name, scale_factor=scale)
			)
		root = writer.write_group('', handles)
		writer.close(root)
		return out_path

	def write_latest_json(
		self,
		reference_time: datetime,
		valid_times: Iterable[datetime],
		variable_names: List[str],
		grid_nx: int,
		grid_ny: int,
		temporal_resolution_seconds: int = 10800,
		grid_lat_min: Optional[float] = None,
		grid_lon_min: Optional[float] = None,
	):
		"""Write domain-level latest.json for map clients and nginx static serving."""
		now = datetime.now(timezone.utc)
		payload = {
			'reference_time': reference_time.replace(tzinfo=timezone.utc).isoformat().replace('+00:00', 'Z'),
			'last_modified_time': now.isoformat().replace('+00:00', 'Z'),
			'completed': True,
			'valid_times': [
				vt.replace(tzinfo=timezone.utc).isoformat().replace('+00:00', 'Z')
				for vt in valid_times
			],
			'variables': sorted(variable_names),
			'grid_nx': grid_nx,
			'grid_ny': grid_ny,
			'grid_kind': 'regular_ll',
			'grid_dx': 0.25,
			'grid_dy': 0.25,
			'grid_dx_unit': 'degree',
			'grid_projection': 'regular_ll',
			'temporal_resolution_seconds': temporal_resolution_seconds,
		}
		if grid_lat_min is not None:
			payload['grid_lat_min'] = grid_lat_min
		if grid_lon_min is not None:
			payload['grid_lon_min'] = grid_lon_min
		path = os.path.join(self.domain_dir, 'latest.json')
		with open(path, 'w', encoding='utf-8') as fout:
			json.dump(payload, fout, indent=2)
		return path
