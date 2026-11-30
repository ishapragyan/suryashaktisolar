from suryasakti_solar.setup.roles import ensure_suryasakti_roles


def after_install():
	"""Provision initial Suryasakti Solar roles after app installation."""
	ensure_suryasakti_roles()


def after_migrate():
	"""Ensure required Suryasakti Solar roles exist after migrations."""
	ensure_suryasakti_roles()
