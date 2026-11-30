import frappe
from frappe import _

from suryasakti_solar.setup.roles import SURYASAKTI_ROLES

ADMIN_ROLES = frozenset({"Administrator", "System Manager", "ERP Administrator"})
EXECUTIVE_ROLES = frozenset({"Management", *ADMIN_ROLES})


def has_app_permission(user=None):
	"""Return True if user is a Desk user permitted to open Suryasakti Solar."""
	user = user or frappe.session.user
	if not user or user == "Guest":
		return False
	if user == "Administrator":
		return True
	user_roles = set(frappe.get_roles(user))
	if user_roles.intersection(SURYASAKTI_ROLES):
		return True
	return frappe.db.get_value("User", user, "user_type") == "System User"


def require_suryasakti_access(allowed_roles=None):
	"""Enforce Desk authentication and optional role membership server-side."""
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication is required."), frappe.PermissionError)
	if frappe.session.user == "Administrator":
		return

	user_roles = set(frappe.get_roles(frappe.session.user))
	if user_roles.intersection(ADMIN_ROLES):
		return

	if allowed_roles:
		if not user_roles.intersection(set(allowed_roles) | EXECUTIVE_ROLES):
			frappe.throw(_("You do not have permission to perform this action."), frappe.PermissionError)
	elif not has_app_permission(frappe.session.user):
		frappe.throw(_("You do not have access to Suryasakti Solar."), frappe.PermissionError)
