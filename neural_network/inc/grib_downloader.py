# coding: utf-8

"""
BBox-limited NOAA GFS GRIB download for Paraglidable Stenar ingest.

Self-contained weather fetch — no dependency on synced gfs_global OM.
"""

import datetime
import os
import re
import urllib.request
from typing import List, Optional, Sequence, Tuple

import requests

from inc.dataset import GfsData
from inc.paraglidable_bbox import bbox_for_name
from inc.verbose import Verbose


class GribDownloadError(Exception):
	pass


GFS_GRID = '0p25'
VALID_HOURS = (6, 12, 18)
NOMADS_FILTER = 'https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_{grid}.pl'


def _run_id_to_reference_time(run_id: str) -> datetime.datetime:
	"""Parse NOAA run id YYYYMMDDHH to UTC datetime."""
	if len(run_id) != 10 or not run_id.isdigit():
		raise GribDownloadError('Invalid GFS run id: %s' % run_id)
	return datetime.datetime(
		int(run_id[0:4]),
		int(run_id[4:6]),
		int(run_id[6:8]),
		int(run_id[8:10]),
		tzinfo=datetime.timezone.utc,
	)


def reference_time_iso(run_id: str) -> str:
	return _run_id_to_reference_time(run_id).isoformat().replace('+00:00', 'Z')


def get_latest_gfs_run_ids(grid: str = GFS_GRID, limit: int = 4) -> List[str]:
	"""Return newest GFS run ids (YYYYMMDDHH) from NOAA nomads filter index."""
	url = NOMADS_FILTER.format(grid=grid)
	try:
		content = urllib.request.urlopen(url, timeout=60).read().decode('utf-8')
	except OSError as exc:
		raise GribDownloadError('Failed to list GFS runs from NOAA: %s' % exc) from exc

	forecast_dates = re.findall(r'">gfs\.([0-9]+)</a>', content)
	if not forecast_dates:
		raise GribDownloadError('No GFS runs found on NOAA filter index')

	run_ids = []
	for date_part in forecast_dates[0:2]:
		url2 = NOMADS_FILTER.format(grid=grid) + '?dir=%2Fgfs.' + date_part
		try:
			content2 = urllib.request.urlopen(url2, timeout=60).read().decode('utf-8')
		except OSError as exc:
			raise GribDownloadError('Failed to list GFS cycles for %s: %s' % (date_part, exc)) from exc
		for hour_part in re.findall(r'gfs\.' + date_part + r'%2F([0-9]{2})', content2):
			run_ids.append(date_part + hour_part)

	if not run_ids:
		raise GribDownloadError('No GFS run cycles found on NOAA')
	return run_ids[:limit]


def _probe_run_url(run_id: str, grid: str = GFS_GRID) -> str:
	"""Minimal NOMADS filter URL to test whether a GFS run has published GRIB."""
	init_hour = int(run_id[-2:])
	dir_part = run_id[0:8] + '%2F' + run_id[-2:]
	return (
		NOMADS_FILTER.format(grid=grid)
		+ '?file=gfs.t'
		+ ('%02d' % init_hour)
		+ 'z.pgrb2.'
		+ grid
		+ '.f000&var_TMP=on&lev_500_mb=on'
		+ '&leftlon=0&rightlon=360&toplat=90&bottomlat=-90'
		+ '&dir=%2Fgfs.'
		+ dir_part
		+ '%2Fatmos'
	)


def is_gfs_run_available(run_id: str, grid: str = GFS_GRID) -> bool:
	"""True when NOAA has published at least f000 for this GFS run."""
	try:
		response = requests.head(_probe_run_url(run_id, grid), timeout=30, allow_redirects=True)
		return response.status_code == 200
	except requests.RequestException:
		return False


def resolve_latest_gfs_reference_time() -> Tuple[str, datetime.datetime]:
	run_ids = get_latest_gfs_run_ids()
	for run_id in run_ids:
		if is_gfs_run_available(run_id):
			if run_id != run_ids[0]:
				Verbose.print_text(
					0,
					'Latest GFS run %s not yet on NOAA; using %s'
					% (run_ids[0], run_id),
				)
			return reference_time_iso(run_id), _run_id_to_reference_time(run_id)
	raise GribDownloadError('No published GFS runs found on NOAA')


def bbox_filter_bounds(bbox_name: str) -> Tuple[float, float, float, float]:
	min_lat, max_lat, min_lon, max_lon = bbox_for_name(bbox_name)
	return min_lon, max_lon, max_lat, min_lat


def build_filter_url(
	run_id: str,
	forecast_hour: int,
	bbox_name: str,
	grid: str = GFS_GRID,
) -> str:
	leftlon, rightlon, toplat, bottomlat = bbox_filter_bounds(bbox_name)
	init_hour = int(run_id[-2:])
	gfs = GfsData()
	dir_part = run_id[0:8] + '%2F' + run_id[-2:]
	return (
		NOMADS_FILTER.format(grid=grid)
		+ '?file=gfs.t'
		+ ('%02d' % init_hour)
		+ 'z.pgrb2.'
		+ grid
		+ '.f'
		+ ('%03d' % forecast_hour)
		+ '&'
		+ gfs.g_grib_url_levels
		+ '&'
		+ gfs.g_grib_url_meteovars
		+ '&leftlon='
		+ str(leftlon)
		+ '&rightlon='
		+ str(rightlon)
		+ '&toplat='
		+ str(toplat)
		+ '&bottomlat='
		+ str(bottomlat)
		+ '&dir=%2Fgfs.'
		+ dir_part
		+ '%2Fatmos'
	)


def grib_cache_path(cache_dir: str, valid_time: datetime.datetime) -> str:
	return os.path.join(cache_dir, valid_time.strftime('%Y-%m-%d-%H') + '.grib2')


def forecast_hours_for_day(reference_time: datetime.datetime, forecast_day: datetime.date) -> List[int]:
	"""Forecast-hour offsets from GFS init for 06/12/18 UTC on forecast_day."""
	init_hour = reference_time.hour
	day_offset = (forecast_day - reference_time.date()).days
	hours = []
	for valid_hour in VALID_HOURS:
		offset = valid_hour + 24 * day_offset - init_hour
		if offset >= 0:
			hours.append(offset)
	return hours


def forecast_day_valid_times(reference_time: datetime.datetime, forecast_day: datetime.date) -> List[datetime.datetime]:
	return [
		datetime.datetime(
			forecast_day.year, forecast_day.month, forecast_day.day, hour, 0,
			tzinfo=datetime.timezone.utc,
		)
		for hour in VALID_HOURS
	]


def forecast_day_grib_paths(cache_dir: str, forecast_day: datetime.date) -> List[str]:
	"""Cache paths for 06/12/18 UTC valid times on forecast_day (always three slots)."""
	return [
		grib_cache_path(cache_dir, valid_time)
		for valid_time in forecast_day_valid_times(None, forecast_day)
	]


def forecast_day_grib_plan(
	cache_dir: str,
	run_id: str,
	reference_time: datetime.datetime,
	forecast_day: datetime.date,
	bbox_name: str,
) -> List[Tuple[str, datetime.datetime, int]]:
	"""Return (local_path, valid_time, forecast_hour) downloadable from this GFS run."""
	plan = []
	for valid_time in forecast_day_valid_times(reference_time, forecast_day):
		offset = int((valid_time - reference_time).total_seconds() // 3600)
		if offset < 0:
			continue
		plan.append((
			grib_cache_path(cache_dir, valid_time),
			valid_time,
			offset,
		))
	return plan


def download_grib(url: str, path: str):
	os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
	tmp_path = path + '.downloading'
	Verbose.print_text(1, url)
	try:
		response = requests.get(url, stream=True, timeout=600)
		response.raise_for_status()
	except requests.RequestException as exc:
		raise GribDownloadError('GRIB download failed: %s' % exc) from exc

	with open(tmp_path, 'wb') as fout:
		for chunk in response.iter_content(chunk_size=1024 * 1024):
			if chunk:
				fout.write(chunk)
	os.rename(tmp_path, path)


def ensure_forecast_day_gribs(
	cache_dir: str,
	run_id: str,
	reference_time: datetime.datetime,
	forecast_day: datetime.date,
	bbox_name: str,
	download: bool = True,
) -> Tuple[List[str], List[str]]:
	"""
	Download bbox-filtered GRIB for 06/12/18 UTC slots available from this GFS run.

	Returns (all_cache_paths, freshly_downloaded_paths). Inference needs all three
	cache paths; earlier cron runs may have already filled morning slots.
	"""
	downloaded = []
	for path, valid_time, forecast_hour in forecast_day_grib_plan(
		cache_dir, run_id, reference_time, forecast_day, bbox_name
	):
		if download and (not os.path.isfile(path) or os.path.getsize(path) < 5000):
			url = build_filter_url(run_id, forecast_hour, bbox_name)
			download_grib(url, path)
			downloaded.append(path)
	return forecast_day_grib_paths(cache_dir, forecast_day), downloaded


def remove_grib_files(paths: Sequence[str]):
	for path in paths:
		try:
			os.remove(path)
		except OSError:
			pass
