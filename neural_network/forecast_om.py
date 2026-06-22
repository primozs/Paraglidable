# coding: utf-8

"""
Open-Meteo forecast entry point for Stenar.

Downloads bbox-limited NOAA GFS GRIB, runs TensorFlow inference, writes
paraglidable_flyability spatial catalog. Self-contained — no gfs_global sync.

Usage:
  export DATA_SPATIAL_DIRECTORY=/path/to/data_spatial
  python forecast_om.py [--models-dir ./bin/models/CLASSIFICATION_1.0.0]
  python forecast_om.py --bbox alps --max-days 3 --dry-run
"""

import argparse
import datetime
import os
import sys

from inc.forecast_om_core import finalize_catalog, process_forecast_day
from inc.gfs_om_reader import compute_bbox_crops, gfs025_global_lat_lon
from inc.grib_downloader import (
	GribDownloadError,
	ensure_forecast_day_gribs,
	forecast_day_grib_paths,
	forecast_day_grib_plan,
	remove_grib_files,
	resolve_latest_gfs_reference_time,
)
from inc.paraglidable_bbox import bbox_for_name
from inc.verbose import Verbose


def _env(name, default):
	return os.environ.get(name, default)


def _parse_iso(ts):
	if ts.endswith('Z'):
		ts = ts[:-1] + '+00:00'
	return datetime.datetime.fromisoformat(ts)


class ForecastOm:

	def __init__(self, models_directory, data_spatial_root=None, bbox_name=None, output_mode=None, grib_cache_dir=None):
		self.data_spatial_root = data_spatial_root or _env('DATA_SPATIAL_DIRECTORY', '')
		self.out_domain = _env('PARAGLIDABLE_SPATIAL_DOMAIN', 'paraglidable_flyability')
		self.models_directory = models_directory
		self.last_run_marker_dir = _env('PARAGLIDABLE_LAST_RUN_DIR', '/tmp/paraglidableFlyabilityRun')
		self.grib_cache_dir = grib_cache_dir or _env('PARAGLIDABLE_GRIB_CACHE', '/tmp/paraglidableGribCache')
		self.bbox_name = bbox_name or _env('PARAGLIDABLE_BBOX', 'full')
		self.nb_days = int(_env('PARAGLIDABLE_FORECAST_DAYS', '10'))
		self.output_mode = output_mode or _env('PARAGLIDABLE_OUTPUT_MODE', 'minimal')
		if self.output_mode not in ('minimal', 'full'):
			raise GribDownloadError('Invalid output mode: %s (use minimal or full)' % self.output_mode)

	def _already_processed(self, reference_time_iso):
		os.makedirs(self.last_run_marker_dir, exist_ok=True)
		key = reference_time_iso.replace(':', '').replace('-', '')
		marker = os.path.join(self.last_run_marker_dir, key)
		return os.path.isfile(marker)

	def _mark_processed(self, reference_time_iso):
		os.makedirs(self.last_run_marker_dir, exist_ok=True)
		key = reference_time_iso.replace(':', '').replace('-', '')
		marker = os.path.join(self.last_run_marker_dir, key)
		with open(marker, 'w', encoding='utf-8') as fout:
			fout.write(reference_time_iso)

	def _crops(self):
		lats, lons = gfs025_global_lat_lon()
		bbox = bbox_for_name(self.bbox_name)
		return compute_bbox_crops(lats, lons, *bbox), lats, lons

	def _run_id_from_reference(self, reference_time: datetime.datetime) -> str:
		return reference_time.strftime('%Y%m%d%H')

	def run(
		self,
		max_days=None,
		dry_run=False,
		keep_grib=False,
		reference_time_iso_override=None,
		run_id_override=None,
	):
		if not self.data_spatial_root and not dry_run:
			raise GribDownloadError('DATA_SPATIAL_DIRECTORY is not set')

		if reference_time_iso_override is not None:
			reference_time_iso_value = reference_time_iso_override
			reference_time = _parse_iso(reference_time_iso_value)
			run_id = run_id_override or self._run_id_from_reference(reference_time)
		else:
			reference_time_iso_value, reference_time = resolve_latest_gfs_reference_time()
			run_id = self._run_id_from_reference(reference_time)

		if self._already_processed(reference_time_iso_value):
			Verbose.print_text(0, 'Skip: already processed %s' % reference_time_iso_value)
			return {'skipped': True, 'reference_time': reference_time_iso_value}

		crops, lats, lons = self._crops()
		nb_days = max_days if max_days is not None else self.nb_days
		start_day = reference_time.date()

		written = []
		processed_days = []
		for day_offset in range(nb_days):
			forecast_day = start_day + datetime.timedelta(days=day_offset)
			Verbose.print_text(0, 'Forecast day %s (bbox=%s)' % (forecast_day, self.bbox_name))

			plan = forecast_day_grib_plan(
				self.grib_cache_dir, run_id, reference_time, forecast_day, self.bbox_name
			)
			if dry_run:
				required = forecast_day_grib_paths(self.grib_cache_dir, forecast_day)
				for path in required:
					state = 'cached' if os.path.isfile(path) and os.path.getsize(path) >= 5000 else 'missing'
					Verbose.print_text(1, '  need %s (%s)' % (path, state))
				for path, valid_time, forecast_hour in plan:
					Verbose.print_text(
						1,
						'  would fetch f%03d valid %s -> %s'
						% (forecast_hour, valid_time.isoformat(), path),
					)
				continue

			try:
				grib_paths, downloaded_paths = ensure_forecast_day_gribs(
					self.grib_cache_dir,
					run_id,
					reference_time,
					forecast_day,
					self.bbox_name,
					download=True,
				)
			except GribDownloadError as exc:
				Verbose.print_text(
					1,
					'  skipped (forecast hour not yet on NOAA: %s)' % exc,
				)
				break

			try:
				out_path = process_forecast_day(
					self.models_directory,
					self.data_spatial_root,
					self.out_domain,
					reference_time,
					forecast_day,
					crops,
					grib_paths,
					output_mode=self.output_mode,
				)
			finally:
				if not keep_grib:
					remove_grib_files(downloaded_paths)

			if out_path is None:
				missing = [
					p for p in grib_paths
					if not os.path.isfile(p) or os.path.getsize(p) < 5000
				]
				if missing:
					Verbose.print_text(
						1,
						'  skipped (need 06/12/18 UTC GRIB; missing %d of %d)'
						% (len(missing), len(grib_paths)),
					)
				else:
					Verbose.print_text(1, '  skipped (missing or invalid GRIB)')
				continue
			Verbose.print_text(0, '  wrote %s' % out_path)
			written.append(out_path)
			processed_days.append(forecast_day)

		meta = None
		if written and not dry_run:
			meta = finalize_catalog(
				self.data_spatial_root,
				self.out_domain,
				reference_time,
				processed_days,
				crops,
				lats,
				lons,
				output_mode=self.output_mode,
			)
			self._mark_processed(reference_time_iso_value)

		return {
			'reference_time': reference_time_iso_value,
			'run_id': run_id,
			'written': written,
			'grid': meta,
			'bbox': self.bbox_name,
			'output_mode': self.output_mode,
		}


def main():
	parser = argparse.ArgumentParser(description='Paraglidable GRIB-in / OM-out forecast')
	parser.add_argument(
		'--models-dir',
		default='./bin/models/CLASSIFICATION_1.0.0',
		help='Trained model directory',
	)
	parser.add_argument(
		'--bbox',
		choices=['full', 'alps'],
		default=_env('PARAGLIDABLE_BBOX', 'full'),
		help='Geographic crop (default: full Paraglidable bbox)',
	)
	parser.add_argument('--max-days', type=int, default=None, help='Limit forecast days (default: 10)')
	parser.add_argument(
		'--output-mode',
		choices=['minimal', 'full'],
		default=_env('PARAGLIDABLE_OUTPUT_MODE', 'minimal'),
		help='Spatial variables: minimal (flyability+crossability) or full (28 channels)',
	)
	parser.add_argument('--dry-run', action='store_true', help='Print GRIB plan only, no download or inference')
	parser.add_argument('--keep-grib', action='store_true', help='Keep downloaded GRIB files after run')
	args = parser.parse_args()

	try:
		forecast = ForecastOm(args.models_dir, bbox_name=args.bbox, output_mode=args.output_mode)
		result = forecast.run(
			max_days=args.max_days,
			dry_run=args.dry_run,
			keep_grib=args.keep_grib,
		)
	except GribDownloadError as exc:
		print(exc, file=sys.stderr)
		sys.exit(1)

	if result.get('skipped'):
		print('Already processed', result['reference_time'])
		return

	print('reference_time:', result['reference_time'])
	print('run_id:', result.get('run_id'))
	print('bbox:', result['bbox'])
	print('output_mode:', result.get('output_mode', 'minimal'))
	print('written timesteps:', len(result.get('written', [])))
	if result.get('grid'):
		print('output grid:', result['grid'])


if __name__ == '__main__':
	main()
