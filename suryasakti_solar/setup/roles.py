import frappe
from frappe.permissions import add_permission, setup_custom_perms, update_permission_property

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

# Role -> {DocType: tuple of permission flags}
# Applied via Custom DocPerm idempotently without disturbing existing standard DocPerms.
ROLE_STANDARD_PERMISSIONS = {
	"ERP Administrator": {
		"Lead": ("read", "write", "create", "delete", "report"),
		"Opportunity": ("read", "write", "create", "delete", "report"),
		"Customer": ("read", "write", "create", "delete", "report"),
		"Quotation": ("read", "write", "create", "submit", "cancel", "delete", "report"),
		"Sales Order": ("read", "write", "create", "submit", "cancel", "delete", "report"),
		"Solar Project": ("read", "write", "create", "delete", "report"),
		"Task": ("read", "write", "create", "delete", "report"),
		"Item": ("read", "write", "create", "delete", "report"),
		"Warehouse": ("read", "write", "create", "delete", "report"),
		"Stock Entry": ("read", "write", "create", "submit", "cancel", "delete", "report"),
		"Material Request": ("read", "write", "create", "submit", "cancel", "delete", "report"),
		"Purchase Order": ("read", "write", "create", "submit", "cancel", "delete", "report"),
		"Purchase Receipt": ("read", "write", "create", "submit", "cancel", "delete", "report"),
		"Supplier": ("read", "write", "create", "delete", "report"),
		"Supplier Quotation": ("read", "write", "create", "submit", "cancel", "delete", "report"),
		"Delivery Note": ("read", "write", "create", "submit", "cancel", "delete", "report"),
		"e-Waybill Log": ("read", "report"),
		"File": ("read", "write", "create", "delete"),
		"Issue": ("read", "write", "create", "delete", "report"),
		"Sales Invoice": ("read", "write", "create", "submit", "cancel", "delete", "report"),
		"Purchase Invoice": ("read", "write", "create", "submit", "cancel", "delete", "report"),
		"Payment Entry": ("read", "write", "create", "submit", "cancel", "delete", "report"),
		"GST Settings": ("read", "write"),
		"Company": ("read", "write"),
		"Role": ("read",),
		"Address": ("read", "write", "create"),
	},
	"Management": {
		"Lead": ("read", "report"),
		"Opportunity": ("read", "report"),
		"Customer": ("read", "report"),
		"Quotation": ("read", "report"),
		"Sales Order": ("read", "report"),
		"Solar Project": ("read", "report"),
		"Task": ("read", "report"),
		"Item": ("read", "report"),
		"Warehouse": ("read", "report"),
		"Stock Entry": ("read", "report"),
		"Material Request": ("read", "report"),
		"Purchase Order": ("read", "report"),
		"Purchase Receipt": ("read", "report"),
		"Supplier": ("read", "report"),
		"Supplier Quotation": ("read", "report"),
		"Delivery Note": ("read", "report"),
		"e-Waybill Log": ("read", "report"),
		"File": ("read",),
		"Issue": ("read", "report"),
		"Sales Invoice": ("read", "report"),
		"Purchase Invoice": ("read", "report"),
		"Payment Entry": ("read", "report"),
		"Company": ("read",),
		"Address": ("read",),
	},
	"Sales Executive": {
		"Lead": ("read", "write", "create", "report"),
		"Opportunity": ("read", "write", "create", "report"),
		"Customer": ("read", "write", "create", "report"),
		"Quotation": ("read", "write", "create", "report"),
		"Sales Order": ("read", "report"),
		"Solar Project": ("read",),
		"Item": ("read",),
		"File": ("read", "write", "create"),
		"Company": ("read",),
		"Address": ("read", "write", "create"),
	},
	"Sales Manager": {
		"Lead": ("read", "write", "create", "report"),
		"Solar Project": ("read", "write", "create", "report"),
		"Item": ("read",),
		"File": ("read", "write", "create"),
		"Address": ("read", "write", "create"),
	},
	"Project Manager": {
		"Lead": ("read", "report"),
		"Opportunity": ("read", "report"),
		"Customer": ("read", "report"),
		"Quotation": ("read", "report"),
		"Sales Order": ("read", "report"),
		"Solar Project": ("read", "write", "create", "report"),
		"Task": ("read", "write", "create", "report"),
		"Item": ("read",),
		"Warehouse": ("read",),
		"Stock Entry": ("read", "report"),
		"Material Request": ("read", "write", "create", "report"),
		"Purchase Order": ("read", "report"),
		"Purchase Receipt": ("read", "report"),
		"Delivery Note": ("read", "report"),
		"e-Waybill Log": ("read", "report"),
		"File": ("read", "write", "create"),
		"Issue": ("read", "report"),
		"Sales Invoice": ("read", "report"),
		"Purchase Invoice": ("read", "report"),
		"Company": ("read",),
		"Address": ("read",),
	},
	"Inventory Manager": {
		"Item": ("read", "write", "create", "report"),
		"Warehouse": ("read", "write", "create", "report"),
		"Stock Entry": ("read", "write", "create", "submit", "report"),
		"Material Request": ("read", "write", "create", "submit", "report"),
		"Purchase Order": ("read", "report"),
		"Purchase Receipt": ("read", "write", "create", "submit", "report"),
		"Delivery Note": ("read", "report"),
		"Solar Project": ("read",),
		"Sales Order": ("read",),
		"Supplier": ("read",),
		"File": ("read", "write", "create"),
		"Company": ("read",),
	},
	"Purchase Manager": {
		"Solar Project": ("read",),
		"Item": ("read",),
		"Warehouse": ("read",),
		"Purchase Order": ("read", "write", "create", "submit", "report"),
		"Purchase Receipt": ("read", "report"),
		"Supplier": ("read", "write", "create", "report"),
		"Supplier Quotation": ("read", "write", "create", "submit", "report"),
		"File": ("read", "write", "create"),
		"Company": ("read",),
	},
	"Warehouse Staff": {
		"Item": ("read",),
		"Warehouse": ("read",),
		"Stock Entry": ("read", "write", "create", "report"),
		"Material Request": ("read", "write", "create", "report"),
		"Purchase Receipt": ("read", "write", "create", "report"),
		"Delivery Note": ("read", "write", "create", "report"),
		"Solar Project": ("read",),
		"File": ("read", "write", "create"),
		"Company": ("read",),
	},
	"Installation Supervisor": {
		"Solar Project": ("read", "write", "report"),
		"Task": ("read", "write", "create", "report"),
		"Customer": ("read",),
		"Item": ("read",),
		"Stock Entry": ("read",),
		"Delivery Note": ("read",),
		"File": ("read", "write", "create"),
		"Company": ("read",),
		"Address": ("read",),
	},
	"Installation Technician": {
		"Solar Project": ("read",),
		"Task": ("read", "write", "report"),
		"File": ("read", "create"),
		"Company": ("read",),
	},
	"Service Manager": {
		"Issue": ("read", "write", "create", "report"),
		"Customer": ("read",),
		"Solar Project": ("read",),
		"Solar Installation": ("read",),
		"Solar Handover": ("read",),
		"Item": ("read",),
		"Warehouse": ("read",),
		"Stock Entry": ("read", "write", "create", "submit"),
		"File": ("read", "write", "create"),
		"Company": ("read",),
	},
	"Service Technician": {
		"Issue": ("read", "write", "report"),
		"Customer": ("read",),
		"Solar Project": ("read",),
		"Solar Installation": ("read",),
		"Item": ("read",),
		"Warehouse": ("read",),
		"Stock Entry": ("read", "write", "create", "submit"),
		"File": ("read", "create"),
		"Company": ("read",),
	},
	"Accounts Manager": {
		"Solar Project": ("read", "report"),
		"Sales Invoice": ("read", "write", "create", "submit", "report"),
		"Purchase Invoice": ("read", "write", "create", "submit", "report"),
		"Sales Order": ("read",),
		"Purchase Order": ("read",),
		"Delivery Note": ("read",),
		"Purchase Receipt": ("read",),
		"File": ("read", "write", "create"),
	},
	"Logistics Executive": {
		"Delivery Note": ("read", "report"),
		"e-Waybill Log": ("read", "report"),
		"Sales Order": ("read",),
		"Purchase Receipt": ("read",),
		"Customer": ("read",),
		"Supplier": ("read",),
		"Address": ("read",),
		"Solar Project": ("read",),
		"GST Settings": ("read",),
		"Company": ("read",),
		"File": ("read", "write", "create"),
	},
}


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


def ensure_suryasakti_role_permissions():
	"""Provision least-privilege Custom DocPerms across standard ERPNext DocTypes for Suryasakti roles."""
	ensured_doctypes = set()
	for role, doctypes_map in ROLE_STANDARD_PERMISSIONS.items():
		if not frappe.db.exists("Role", role):
			continue
		for doctype, flags in doctypes_map.items():
			if not frappe.db.exists("DocType", doctype):
				continue
			setup_custom_perms(doctype)
			if not frappe.db.get_value(
				"Custom DocPerm", {"parent": doctype, "role": role, "permlevel": 0, "if_owner": 0}
			):
				add_permission(doctype, role, permlevel=0, ptype="read")
			for ptype in flags:
				update_permission_property(doctype, role, 0, ptype, 1, validate=False)
			ensured_doctypes.add(doctype)

	for doctype in ensured_doctypes:
		frappe.clear_cache(doctype=doctype)
