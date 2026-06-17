# coding: utf-8

"""Paraglidable forecast display bounding box (matches www/js/paraglidable_lib.js)."""

MIN_LAT = 31.952
MAX_LAT = 66.5
MIN_LON = -10.55
MAX_LON = 33.75

# Smaller subset for minimal Open-Meteo tracer runs
ALPS_MIN_LAT = 43.0
ALPS_MAX_LAT = 48.0
ALPS_MIN_LON = 4.0
ALPS_MAX_LON = 17.0


def bbox_for_name(name: str):
	name = (name or 'full').lower()
	if name == 'alps':
		return ALPS_MIN_LAT, ALPS_MAX_LAT, ALPS_MIN_LON, ALPS_MAX_LON
	return MIN_LAT, MAX_LAT, MIN_LON, MAX_LON
