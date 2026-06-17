# coding: utf-8

"""
Channel names for paraglidable_flyability spatial catalog output.

Indices match predictions_data_sample in inc/predict.py (tiler export).
"""

SPATIAL_OUTPUT_VARIABLES = [
	'geopotential_height_1000hPa',
	'geopotential_height_900hPa',
	'geopotential_height_800hPa',
	'geopotential_height_700hPa',
	'geopotential_height_600hPa',
	'flyability_1000hPa',
	'flyability_900hPa',
	'flyability_800hPa',
	'flyability_700hPa',
	'flyability_600hPa',
	'crossability',
	'wind_flyability_1000hPa',
	'wind_flyability_900hPa',
	'wind_flyability_800hPa',
	'wind_flyability_700hPa',
	'wind_flyability_600hPa',
	'humidity_flyability',
	'attractiveness',
	'wind_u_1000hPa_12h',
	'wind_u_900hPa_12h',
	'wind_u_800hPa_12h',
	'wind_u_700hPa_12h',
	'wind_u_600hPa_12h',
	'wind_v_1000hPa_12h',
	'wind_v_900hPa_12h',
	'wind_v_800hPa_12h',
	'wind_v_700hPa_12h',
	'wind_v_600hPa_12h',
]

MINIMAL_SPATIAL_VARIABLES = ['flyability', 'crossability']
