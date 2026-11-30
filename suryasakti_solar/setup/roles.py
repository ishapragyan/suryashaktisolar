import frappe

SURYASAKTI_ROLES = (
	"System Manager",
	"ERP Administrator",
	"Management",
	"Sales Manager",
	"Sales Executive",
	"Project Manager",
	"Inventory Manager",
	"Purchase Manager",
	"Warehouse Staff",
	"Installation Supervisor",
	"Installation Technician",
	"Service Manager",
	"Service Technician",
	"Accounts Manager",
	"Logistics Executive",
)


def ensure_suryasakti_roles():
	"""Create any missing Suryasakti Solar roles idempotently without altering existing roles."""
	for role_name in SURYASAKTI_ROLES:
		if frappe.db.exists("Role", role_name):
			continue
		role = frappe.get_doc(
			{
				"doctype": "Role",
				"role_name": role_name,
				"desk_access": 1,
				"is_custom": 1,
			}
		)
		role.insert(ignore_permissions=True)
