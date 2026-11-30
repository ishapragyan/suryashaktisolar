import frappe
from frappe import _
from frappe.utils import flt


def validate_solar_quotation(doc, method=None):
	"""Validate solar fields and pull defaults from linked Approved Site Survey."""
	for fieldname, label in (
		("system_capacity_kw", "System Capacity (kW)"),
		("installation_charges", "Installation Charges"),
	):
		value = doc.get(fieldname)
		if value is not None and flt(value) < 0:
			frappe.throw(_("{0} cannot be negative.").format(_(label)))

	if doc.get("solar_site_survey"):
		survey = frappe.db.get_value(
			"Solar Site Survey",
			doc.solar_site_survey,
			["survey_status", "recommended_capacity_kw", "project"],
			as_dict=True,
		)
		if survey:
			if not doc.get("system_capacity_kw") and survey.recommended_capacity_kw:
				doc.system_capacity_kw = survey.recommended_capacity_kw
			if not doc.get("solar_project") and survey.project:
				doc.solar_project = survey.project


def on_submit_solar_quotation(doc, method=None):
	"""Ensure linked Site Survey is Approved before submitting Quotation, and update Lead stage."""
	if doc.get("solar_site_survey"):
		status = frappe.db.get_value("Solar Site Survey", doc.solar_site_survey, "survey_status")
		if status != "Approved":
			frappe.throw(
				_("Linked Solar Site Survey {0} must be Approved before submitting this Quotation.").format(
					doc.solar_site_survey
				)
			)

	if doc.quotation_to == "Lead" and doc.party_name and frappe.db.has_column("Lead", "solar_stage"):
		frappe.db.set_value("Lead", doc.party_name, "solar_stage", "Quotation Sent")


def validate_solar_sales_order(doc, method=None):
	"""Carry solar survey, capacity, warranty, and project from linked Quotation."""
	for fieldname, label in (
		("system_capacity_kw", "System Capacity (kW)"),
		("installation_charges", "Installation Charges"),
	):
		value = doc.get(fieldname)
		if value is not None and flt(value) < 0:
			frappe.throw(_("{0} cannot be negative.").format(_(label)))

	quotation_name = next((item.prevdoc_docname for item in (doc.items or []) if item.prevdoc_docname), None)
	if not quotation_name:
		return

	q_data = frappe.db.get_value(
		"Quotation",
		quotation_name,
		["solar_site_survey", "solar_project", "system_capacity_kw", "installation_charges", "warranty_terms"],
		as_dict=True,
	)
	if not q_data:
		return

	for field in ("solar_site_survey", "system_capacity_kw", "installation_charges", "warranty_terms"):
		if not doc.get(field) and q_data.get(field):
			doc.set(field, q_data.get(field))
	if not doc.get("project") and q_data.get("solar_project"):
		doc.project = q_data.solar_project


def on_submit_solar_sales_order(doc, method=None):
	"""Mark originating Lead as Converted when Sales Order is submitted."""
	if not frappe.db.has_column("Lead", "solar_stage"):
		return
	lead_name = frappe.db.get_value("Customer", doc.customer, "lead_name") if doc.customer else None
	if lead_name:
		frappe.db.set_value("Lead", lead_name, "solar_stage", "Converted")


def get_project_dashboard_data(data):
	"""Append Solar Engineering & Operations DocTypes to Project Connections."""
	transactions = data.setdefault("transactions", [])
	transactions.append(
		{
			"label": _("Solar Engineering"),
			"items": [
				"Solar Site Survey",
				"Solar Material Requirement",
				"Solar Installation",
				"Installation Inspection",
				"Solar Commissioning",
				"Solar Handover",
				"Solar E-Way Bill",
				"Solar Service Visit",
			],
		}
	)
	return data


@frappe.whitelist()
def create_or_link_solar_project(sales_order_name):
	"""Idempotently create or link a Solar Project from a confirmed Sales Order."""
	so = frappe.get_doc("Sales Order", sales_order_name)
	so.check_permission("read")
	frappe.has_permission("Project", "create", throw=True)

	if so.docstatus != 1:
		frappe.throw(_("Please submit Sales Order {0} before creating a Project.").format(so.name))

	if so.project and frappe.db.exists("Project", so.project):
		return {"project": so.project, "created": False}

	existing_project = frappe.db.get_value("Project", {"sales_order": so.name}, "name")
	if existing_project:
		frappe.db.set_value("Sales Order", so.name, "project", existing_project)
		return {"project": existing_project, "created": False}

	quotation_name = next((item.prevdoc_docname for item in (so.items or []) if item.prevdoc_docname), None)
	project_title = f"{so.customer_name} - {so.name}"
	project = frappe.get_doc(
		{
			"doctype": "Project",
			"project_name": project_title,
			"company": so.company,
			"customer": so.customer,
			"sales_order": so.name,
			"quotation": quotation_name,
			"solar_site_survey": so.get("solar_site_survey"),
			"system_capacity_kw": so.get("system_capacity_kw"),
			"site_address": so.get("shipping_address_name") or so.get("customer_address"),
			"solar_project_stage": "Approved",
			"status": "Open",
			"expected_start_date": so.transaction_date,
			"expected_end_date": so.delivery_date,
			"estimated_costing": so.base_grand_total,
		}
	).insert()

	frappe.db.set_value("Sales Order", so.name, "project", project.name)
	if so.get("solar_site_survey") and not frappe.db.get_value("Solar Site Survey", so.solar_site_survey, "project"):
		frappe.db.set_value("Solar Site Survey", so.solar_site_survey, "project", project.name)

	return {"project": project.name, "created": True}
