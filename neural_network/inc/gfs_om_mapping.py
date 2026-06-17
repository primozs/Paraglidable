# coding: utf-8

"""
Open-Meteo GFS OM child names for Paraglidable GfsData parameters.

See docs/OPENMETEO_INTEGRATION.md for the full table.
"""

from inc.dataset import GfsData

PRESSURE_LEVELS_HPA = [1000, 900, 800, 700, 600, 500, 400, 300, 200]

# GRIB parameter name -> Open-Meteo surface / column child name
SURFACE_OM_NAMES = {
	'Precipitable water': 'total_column_integrated_water_vapour',
	'Cloud water': 'cloud_water',
}

# GRIB parameter name -> Open-Meteo pressure-level name prefix
PRESSURE_OM_PREFIX = {
	'Vertical velocity': 'vertical_velocity',
	'Geopotential height': 'geopotential_height',
	'Absolute vorticity': 'absolute_vorticity',
	'Temperature': 'temperature',
	'Relative humidity': 'relative_humidity',
	'U component of wind': 'wind_u_component',
	'V component of wind': 'wind_v_component',
}


def om_child_name(grib_param_name, level_hpa=None):
	"""Map one GfsData parameter tuple entry to an OM variable child name."""
	if level_hpa is None:
		try:
			return SURFACE_OM_NAMES[grib_param_name]
		except KeyError as exc:
			raise KeyError('Unknown surface GFS parameter: %s' % grib_param_name) from exc
	prefix = PRESSURE_OM_PREFIX.get(grib_param_name)
	if prefix is None:
		raise KeyError('Unknown pressure GFS parameter: %s' % grib_param_name)
	return '%s_%dhPa' % (prefix, level_hpa)


def om_child_names_for_parameters_vector(parameters_vector):
	"""Return OM child names in the same order as parameters_vector."""
	names = []
	for param in parameters_vector:
		grib_name, levels = param
		if not levels:
			raise ValueError('Empty levels for parameter: %s' % (param,))
		level_type, level_value = levels[0]
		if level_type == 'isobaricInhPa':
			names.append(om_child_name(grib_name, level_hpa=level_value))
		elif level_type in ('entireAtmosphere', 'unknown', 'atmosphereSingleLayer') or grib_name in SURFACE_OM_NAMES:
			names.append(om_child_name(grib_name))
		else:
			raise ValueError('Unsupported level type: %s in %s' % (level_type, param))
	return names


def parameters_vector_all_om_names():
	return om_child_names_for_parameters_vector(GfsData().parameters_vector_all)


def required_om_children():
	"""Unique OM child names required for full model input."""
	return list(dict.fromkeys(parameters_vector_all_om_names()))
