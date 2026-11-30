import frappe

SOLAR_ITEM_GROUPS = (
	"Solar Panels",
	"Solar Inverters",
	"Solar Batteries",
	"Mounting Structures",
	"DC Cables",
	"AC Cables",
	"Connectors",
	"Junction Boxes",
	"Protection Devices",
	"Earthing Materials",
	"Electrical Accessories",
	"Tools",
	"Installation Consumables",
	"Finished Solar Systems",
)

SOLAR_WAREHOUSE_NAMES = (
	"Main Warehouse",
	"Project Warehouse",
	"Damaged Stock",
	"Returns Warehouse",
)


def ensure_solar_item_groups_and_warehouses():
	"""Create standard solar Item Groups and Warehouses idempotently."""
	for group_name in SOLAR_ITEM_GROUPS:
		if frappe.db.exists("Item Group", group_name):
			continue
		frappe.get_doc(
			{
				"doctype": "Item Group",
				"item_group_name": group_name,
				"parent_item_group": "All Item Groups",
				"is_group": 0,
			}
		).insert(ignore_permissions=True)

	companies = frappe.get_all("Company", fields=["name", "abbr"])
	for comp in companies:
		root_wh = frappe.db.get_value(
			"Warehouse",
			{"company": comp.name, "is_group": 1, "parent_warehouse": ["in", ["", None]]},
			"name",
		)
		if not root_wh:
			root_wh = frappe.db.get_value("Warehouse", {"company": comp.name, "is_group": 1}, "name")
		if not root_wh:
			continue

		for wh_name in SOLAR_WAREHOUSE_NAMES:
			expected_name = f"{wh_name} - {comp.abbr}"
			if frappe.db.exists("Warehouse", expected_name):
				continue
			frappe.get_doc(
				{
					"doctype": "Warehouse",
					"warehouse_name": wh_name,
					"company": comp.name,
					"parent_warehouse": root_wh,
					"is_group": 0,
				}
			).insert(ignore_permissions=True)
