from suryasakti_solar.setup.custom_fields import ensure_solar_custom_fields
from suryasakti_solar.setup.roles import ensure_suryasakti_roles


def after_install():
	"""Provision initial Suryasakti Solar roles and custom fields."""
	ensure_suryasakti_roles()
	ensure_solar_custom_fields()


def after_migrate():
	"""Ensure Suryasakti Solar roles and custom fields stay synced after migrations."""
	ensure_suryasakti_roles()
	ensure_solar_custom_fields()
