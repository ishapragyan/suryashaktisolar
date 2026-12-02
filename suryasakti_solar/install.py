from suryasakti_solar.setup.custom_fields import ensure_solar_custom_fields
from suryasakti_solar.setup.inventory import ensure_solar_item_groups_and_warehouses
from suryasakti_solar.setup.roles import ensure_suryasakti_role_permissions, ensure_suryasakti_roles


def after_install():
	"""Provision initial Suryasakti Solar roles, permissions, custom fields, and inventory masters."""
	ensure_suryasakti_roles()
	ensure_solar_custom_fields()
	ensure_suryasakti_role_permissions()
	ensure_solar_item_groups_and_warehouses()


def after_migrate():
	"""Ensure Suryasakti Solar roles, permissions, custom fields, and inventory masters stay synced."""
	ensure_suryasakti_roles()
	ensure_solar_custom_fields()
	ensure_suryasakti_role_permissions()
	ensure_solar_item_groups_and_warehouses()
