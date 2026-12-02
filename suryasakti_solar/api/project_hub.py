import frappe
from frappe.utils import flt

from suryasakti_solar.api.permissions import require_suryasakti_access

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")


def _safe_list(doctype, filters, fields, order_by="modified desc", limit=50):
	if not frappe.db.exists("DocType", doctype) or not frappe.has_permission(doctype, "read"):
		return []
	return frappe.get_list(doctype, filters=filters, fields=fields, order_by=order_by, limit=limit)


@frappe.whitelist()
def get_project_hub_data(project):
	"""Return all 10 tabs of connected Solar Project data using permission-aware queries."""
	require_suryasakti_access()
	proj = frappe.get_doc("Solar Project", project)
	proj.check_permission("read")

	currency = frappe.db.get_value("Company", proj.company, "default_currency") or "INR"
	customer_doc = None
	if proj.customer and frappe.has_permission("Customer", "read"):
		customer_doc = frappe.db.get_value(
			"Customer",
			proj.customer,
			["name", "customer_name", "customer_group", "territory", "mobile_no", "email_id", "gstin"],
			as_dict=True,
		)

	site_address = None
	if proj.get("site_address") and frappe.has_permission("Address", "read"):
		site_address = frappe.db.get_value(
			"Address",
			proj.site_address,
			["name", "address_title", "address_line1", "city", "state", "pincode"],
			as_dict=True,
		)

	surveys = _safe_list(
		"Solar Site Survey",
		{"project": proj.name},
		["name", "survey_date", "surveyor", "survey_status", "recommended_capacity_kw", "roof_type"],
	)
	if not surveys and proj.get("solar_site_survey"):
		surveys = _safe_list(
			"Solar Site Survey",
			{"name": proj.solar_site_survey},
			["name", "survey_date", "surveyor", "survey_status", "recommended_capacity_kw", "roof_type"],
		)

	quotations = _safe_list(
		"Quotation",
		{"solar_project": proj.name},
		["name", "party_name", "transaction_date", "grand_total", "status"],
	)
	if not quotations and proj.get("quotation"):
		quotations = _safe_list(
			"Quotation",
			{"name": proj.quotation},
			["name", "party_name", "transaction_date", "grand_total", "status"],
		)

	sales_orders = _safe_list(
		"Sales Order",
		{"solar_project": proj.name},
		["name", "customer_name", "transaction_date", "grand_total", "per_delivered", "status"],
	)

	material_planning = _safe_list(
		"Solar Material Requirement",
		{"project": proj.name},
		["name", "sales_order", "required_by_date", "status"],
	)

	material_requests = _safe_list(
		"Material Request",
		{"solar_project": proj.name} if frappe.db.has_column("Material Request", "solar_project") else {"name": ["in", []]},
		["name", "material_request_type", "transaction_date", "status"],
	)
	if not material_requests and frappe.has_permission("Material Request", "read") and frappe.db.has_column("Material Request Item", "solar_project"):
		mr_names = frappe.get_all(
			"Material Request Item",
			filters={"solar_project": proj.name},
			pluck="parent",
			distinct=True,
		)
		if mr_names:
			material_requests = _safe_list(
				"Material Request",
				{"name": ["in", mr_names]},
				["name", "material_request_type", "transaction_date", "status"],
			)

	stock_entries = _safe_list(
		"Stock Entry",
		{"solar_project": proj.name},
		["name", "stock_entry_type", "posting_date", "total_outgoing_value", "docstatus"],
	)

	purchase_orders = []
	if frappe.has_permission("Purchase Order", "read"):
		po_names = set()
		if frappe.db.has_column("Purchase Order", "solar_project"):
			po_names.update(
				frappe.get_all(
					"Purchase Order",
					filters={"solar_project": proj.name},
					pluck="name",
				)
			)
		if frappe.db.has_column("Purchase Order Item", "solar_project"):
			po_names.update(
				frappe.get_all(
					"Purchase Order Item",
					filters={"solar_project": proj.name},
					pluck="parent",
					distinct=True,
				)
			)
		if po_names:
			purchase_orders = _safe_list(
				"Purchase Order",
				{"name": ["in", list(po_names)]},
				["name", "supplier_name", "transaction_date", "grand_total", "status"],
			)

	purchase_receipts = _safe_list(
		"Purchase Receipt",
		{"solar_project": proj.name},
		["name", "supplier_name", "posting_date", "grand_total", "status"],
	)

	installations = _safe_list(
		"Solar Installation",
		{"project": proj.name},
		["name", "stage", "completion_percentage", "installation_date", "team_leader"],
	)
	inspections = _safe_list(
		"Installation Inspection",
		{"project": proj.name},
		["name", "installation", "inspection_date", "inspection_result"],
	)
	commissionings = _safe_list(
		"Solar Commissioning",
		{"project": proj.name},
		["name", "installation", "commissioning_date", "grid_sync_status", "status"],
	)
	handovers = _safe_list(
		"Solar Handover",
		{"project": proj.name},
		["name", "installation", "handover_date", "customer_signoff", "status"],
	)
	service_visits = _safe_list(
		"Solar Service Visit",
		{"project": proj.name},
		["name", "issue", "technician", "visit_date", "visit_status"],
	)

	tasks = _safe_list(
		"Task",
		{"solar_project": proj.name},
		["name", "subject", "status", "priority", "progress", "exp_start_date", "exp_end_date"],
		order_by="creation asc",
	)

	delivery_notes = _safe_list(
		"Delivery Note",
		{"solar_project": proj.name},
		["name", "customer_name", "posting_date", "grand_total", "ewaybill", "status"],
	)
	solar_eway_bills = _safe_list(
		"Solar E-Way Bill",
		{"project": proj.name},
		["name", "delivery_note", "e_waybill_number", "is_demo_simulated", "valid_upto", "status"],
	)
	dn_names = [d.name for d in delivery_notes]
	ewaybills = (
		_safe_list(
			"e-Waybill Log",
			{"reference_doctype": "Delivery Note", "reference_name": ["in", dn_names]},
			["name", "reference_name", "created_on", "valid_upto", "is_cancelled"],
		)
		if dn_names
		else []
	)

	sales_invoices = _safe_list(
		"Sales Invoice",
		{"solar_project": proj.name, "docstatus": ["!=", 2]},
		["name", "posting_date", "grand_total", "outstanding_amount", "status"],
	)
	purchase_invoices = _safe_list(
		"Purchase Invoice",
		{"solar_project": proj.name, "docstatus": ["!=", 2]},
		["name", "supplier_name", "posting_date", "grand_total", "outstanding_amount", "status"],
	)

	attached_targets = [("Solar Project", proj.name)]
	for dt, rows in (
		("Solar Site Survey", surveys),
		("Quotation", quotations),
		("Sales Order", sales_orders),
		("Delivery Note", delivery_notes),
		("Solar E-Way Bill", solar_eway_bills),
		("Solar Installation", installations),
		("Installation Inspection", inspections),
		("Solar Commissioning", commissionings),
		("Solar Handover", handovers),
		("Solar Service Visit", service_visits),
	):
		for r in rows:
			attached_targets.append((dt, r.name))

	files = []
	if frappe.has_permission("File", "read"):
		or_filters = [
			["File", "attached_to_doctype", "=", dt]
			for dt, _dn in attached_targets
		]
		candidate_files = frappe.get_list(
			"File",
			filters={"attached_to_name": ["in", [dn for _dt, dn in attached_targets]]},
			fields=["name", "file_name", "file_url", "attached_to_doctype", "attached_to_name", "creation"],
			order_by="creation desc",
			limit=100,
		)
		target_set = set(attached_targets)
		files = [f for f in candidate_files if (f.attached_to_doctype, f.attached_to_name) in target_set]

	photos = [f for f in files if (f.file_name or "").lower().endswith(IMAGE_EXTENSIONS)]
	documents = [f for f in files if not (f.file_name or "").lower().endswith(IMAGE_EXTENSIONS)]

	versions = frappe.get_all(
		"Version",
		filters={"ref_doctype": "Solar Project", "docname": proj.name},
		fields=["name", "owner", "creation"],
		order_by="creation desc",
		limit=15,
	)

	contract_value = sum(flt(so.grand_total) for so in sales_orders if so.status != "Cancelled") or flt(proj.estimated_costing)
	outstanding = sum(flt(si.outstanding_amount) for si in sales_invoices)
	invoiced_total = sum(flt(si.grand_total) for si in sales_invoices)
	expense_total = sum(flt(pi.grand_total) for pi in purchase_invoices)
	pending_tasks = sum(1 for t in tasks if t.status in ("Open", "Working", "Pending Review", "Overdue"))

	return {
		"currency": currency,
		"project": {
			"name": proj.name,
			"project_name": proj.project_name,
			"status": proj.status,
			"solar_project_stage": proj.get("solar_project_stage") or "Planning",
			"company": proj.company,
			"customer": proj.customer,
			"system_capacity_kw": proj.get("system_capacity_kw") or 0,
			"project_manager": proj.get("project_manager"),
			"expected_start_date": str(proj.expected_start_date or ""),
			"expected_end_date": str(proj.expected_end_date or ""),
			"percent_complete": flt(proj.percent_complete) or (round(sum(flt(i.completion_percentage) for i in installations) / len(installations), 1) if installations else 0.0),
			"contract_value": contract_value,
			"pending_tasks": pending_tasks,
			"outstanding_payments": outstanding,
			"invoiced_total": invoiced_total,
			"expense_total": expense_total,
		},
		"customer": customer_doc,
		"site_address": site_address,
		"surveys": surveys,
		"quotations": quotations,
		"sales_orders": sales_orders,
		"material_planning": material_planning,
		"material_requests": material_requests,
		"stock_entries": stock_entries,
		"purchase_orders": purchase_orders,
		"purchase_receipts": purchase_receipts,
		"installations": installations,
		"inspections": inspections,
		"commissionings": commissionings,
		"handovers": handovers,
		"service_visits": service_visits,
		"tasks": tasks,
		"delivery_notes": delivery_notes,
		"solar_eway_bills": solar_eway_bills,
		"ewaybills": ewaybills,
		"documents": documents,
		"photos": photos,
		"sales_invoices": sales_invoices,
		"purchase_invoices": purchase_invoices,
		"activity": versions,
	}
