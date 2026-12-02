import frappe
from frappe.utils import add_days, now_datetime

from suryasakti_solar.api.permissions import require_suryasakti_access
from suryasakti_solar.suryasakti_solar.doctype.solar_e_way_bill.solar_e_way_bill import (
	has_live_india_compliance_credentials,
)


@frappe.whitelist()
def get_logistics_dashboard(company=None):
	"""Return permission-aware Logistics & E-Way Bill counts, alerts, and Delivery Note queue."""
	require_suryasakti_access()
	frappe.has_permission("Solar E-Way Bill", "read", throw=True)

	filters = {"company": company} if company else {}
	ewbs = frappe.get_list(
		"Solar E-Way Bill",
		filters=filters,
		fields=[
			"name",
			"party_name",
			"delivery_note",
			"project",
			"e_waybill_number",
			"status",
			"is_demo_simulated",
			"transaction_value",
			"valid_upto",
		],
		order_by="modified desc",
		limit_page_length=0,
	)

	now = now_datetime()
	soon = add_days(now, 1)
	counts = {
		"total": len(ewbs),
		"Draft": 0,
		"Pending Generation": 0,
		"Generated": 0,
		"Active": 0,
		"Expiring Soon": 0,
		"Expired": 0,
		"Cancelled": 0,
		"Failed": 0,
	}

	for row in ewbs:
		if row.status in ("Draft", "Validated", "Ready for Generation"):
			counts["Pending Generation"] += 1
		if row.status == "Draft":
			counts["Draft"] += 1
		elif row.status in ("Generated", "In Transit", "Extended"):
			counts["Generated"] += 1
			counts["Active"] += 1
			if row.valid_upto:
				if row.valid_upto < now:
					counts["Expired"] += 1
				elif row.valid_upto <= soon:
					counts["Expiring Soon"] += 1
		elif row.status == "Delivered":
			counts["Generated"] += 1
		elif row.status == "Expired":
			counts["Expired"] += 1
		elif row.status == "Cancelled":
			counts["Cancelled"] += 1
		elif row.status == "Failed":
			counts["Failed"] += 1

	pending_delivery_notes = []
	if frappe.has_permission("Delivery Note", "read"):
		dn_filters = {"docstatus": 1}
		if company:
			dn_filters["company"] = company
		dns = frappe.get_list(
			"Delivery Note",
			filters=dn_filters,
			fields=[
				"name",
				"customer_name",
				"posting_date",
				"base_grand_total",
				"solar_project as project",
				"project as erpnext_project",
				"ewaybill",
			],
			order_by="posting_date desc",
			limit=25,
		)
		linked_dns = {e.delivery_note for e in ewbs if e.delivery_note and e.status not in ("Cancelled", "Failed")}
		pending_delivery_notes = [
			d
			for d in dns
			if d.name not in linked_dns and not d.ewaybill and (d.project or not d.erpnext_project)
		]

	live_ready, live_reason = has_live_india_compliance_credentials(company)
	return {
		"live_ready": live_ready,
		"live_reason": live_reason,
		"counts": counts,
		"eway_bills": ewbs[:25],
		"pending_delivery_notes": pending_delivery_notes,
	}
