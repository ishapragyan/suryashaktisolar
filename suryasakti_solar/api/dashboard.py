import frappe
from frappe import _
from frappe.utils import add_days, add_months, flt, getdate, now_datetime, nowdate

from suryasakti_solar.api.permissions import require_suryasakti_access


NAVIGATION_SECTIONS = [
	{
		"key": "overview",
		"label": "Overview",
		"icon": "layout-dashboard",
		"route": ["suryasakti-overview"],
		"items": [
			{"label": "Executive Dashboard", "route": ["suryasakti-overview"]},
		],
	},
	{
		"key": "crm",
		"label": "CRM",
		"icon": "users",
		"route": ["List", "Lead"],
		"doctype": "Lead",
		"items": [
			{"label": "Leads", "route": ["List", "Lead"], "doctype": "Lead"},
			{"label": "Site Surveys", "route": ["List", "Solar Site Survey"], "doctype": "Solar Site Survey"},
			{"label": "Opportunities", "route": ["List", "Opportunity"], "doctype": "Opportunity"},
			{"label": "Customers", "route": ["List", "Customer"], "doctype": "Customer"},
		],
	},
	{
		"key": "sales",
		"label": "Sales",
		"icon": "badge-indian-rupee",
		"route": ["List", "Quotation"],
		"doctype": "Quotation",
		"items": [
			{"label": "Quotations", "route": ["List", "Quotation"], "doctype": "Quotation"},
			{"label": "Sales Orders", "route": ["List", "Sales Order"], "doctype": "Sales Order"},
		],
	},
	{
		"key": "projects",
		"label": "Projects",
		"icon": "folder-kanban",
		"route": ["List", "Solar Project"],
		"doctype": "Solar Project",
		"items": [
			{"label": "Solar Projects", "route": ["List", "Solar Project"], "doctype": "Solar Project"},
			{"label": "Solar Project Hub", "route": ["solar-project-hub"], "doctype": "Solar Project"},
			{"label": "Project Tasks", "route": ["List", "Task"], "doctype": "Task"},
		],
	},
	{
		"key": "installation",
		"label": "Installation",
		"icon": "wrench",
		"route": ["List", "Solar Installation"],
		"doctype": "Solar Installation",
		"items": [
			{"label": "Solar Installations", "route": ["List", "Solar Installation"], "doctype": "Solar Installation"},
			{"label": "Quality Inspections", "route": ["List", "Installation Inspection"], "doctype": "Installation Inspection"},
			{"label": "Commissioning", "route": ["List", "Solar Commissioning"], "doctype": "Solar Commissioning"},
			{"label": "Customer Handover", "route": ["List", "Solar Handover"], "doctype": "Solar Handover"},
			{"label": "Installation Tasks", "route": ["List", "Task"], "doctype": "Task"},
		],
	},
	{
		"key": "inventory",
		"label": "Inventory",
		"icon": "boxes",
		"route": ["List", "Item"],
		"doctype": "Item",
		"items": [
			{"label": "Items", "route": ["List", "Item"], "doctype": "Item"},
			{"label": "Material Planning", "route": ["List", "Solar Material Requirement"], "doctype": "Solar Material Requirement"},
			{"label": "Warehouses", "route": ["List", "Warehouse"], "doctype": "Warehouse"},
			{"label": "Stock Entries", "route": ["List", "Stock Entry"], "doctype": "Stock Entry"},
			{"label": "Material Requests", "route": ["List", "Material Request"], "doctype": "Material Request"},
		],
	},
	{
		"key": "purchase",
		"label": "Purchase",
		"icon": "shopping-cart",
		"route": ["List", "Purchase Order"],
		"doctype": "Purchase Order",
		"items": [
			{"label": "Purchase Orders", "route": ["List", "Purchase Order"], "doctype": "Purchase Order"},
			{"label": "Purchase Receipts", "route": ["List", "Purchase Receipt"], "doctype": "Purchase Receipt"},
			{"label": "Purchase Invoices", "route": ["List", "Purchase Invoice"], "doctype": "Purchase Invoice"},
		],
	},
	{
		"key": "vendors",
		"label": "Vendors",
		"icon": "building-2",
		"route": ["List", "Supplier"],
		"doctype": "Supplier",
		"items": [
			{"label": "Suppliers", "route": ["List", "Supplier"], "doctype": "Supplier"},
			{"label": "Request for Quotation", "route": ["List", "Request for Quotation"], "doctype": "Request for Quotation"},
			{"label": "Supplier Quotations", "route": ["List", "Supplier Quotation"], "doctype": "Supplier Quotation"},
		],
	},
	{
		"key": "logistics",
		"label": "Logistics & E-Way Bills",
		"icon": "truck",
		"route": ["solar-logistics"],
		"doctype": "Solar E-Way Bill",
		"items": [
			{"label": "Logistics Dashboard", "route": ["solar-logistics"], "doctype": "Solar E-Way Bill"},
			{"label": "Solar E-Way Bills", "route": ["List", "Solar E-Way Bill"], "doctype": "Solar E-Way Bill"},
			{"label": "Delivery Notes", "route": ["List", "Delivery Note"], "doctype": "Delivery Note"},
			{"label": "e-Waybill Logs", "route": ["List", "e-Waybill Log"], "doctype": "e-Waybill Log"},
		],
	},
	{
		"key": "documents",
		"label": "Documents",
		"icon": "file-text",
		"route": ["solar-documents"],
		"doctype": "File",
		"items": [
			{"label": "Documents & Photo Gallery", "route": ["solar-documents"], "doctype": "File"},
			{"label": "All Files", "route": ["List", "File"], "doctype": "File"},
		],
	},
	{
		"key": "services",
		"label": "Services",
		"icon": "headset",
		"route": ["List", "Issue"],
		"doctype": "Issue",
		"items": [
			{"label": "Service Requests", "route": ["List", "Issue"], "doctype": "Issue"},
			{"label": "Service Visits", "route": ["List", "Solar Service Visit"], "doctype": "Solar Service Visit"},
		],
	},
	{
		"key": "accounts",
		"label": "Accounts",
		"icon": "landmark",
		"route": ["List", "Sales Invoice"],
		"doctype": "Sales Invoice",
		"items": [
			{"label": "Sales Invoices", "route": ["List", "Sales Invoice"], "doctype": "Sales Invoice"},
			{"label": "Purchase Invoices", "route": ["List", "Purchase Invoice"], "doctype": "Purchase Invoice"},
			{"label": "Payment Entries", "route": ["List", "Payment Entry"], "doctype": "Payment Entry"},
		],
	},
	{
		"key": "reports",
		"label": "Reports",
		"icon": "bar-chart-3",
		"route": ["query-report", "Solar Project Profitability"],
		"items": [
			{"label": "Solar Project Profitability", "route": ["query-report", "Solar Project Profitability"], "report": "Solar Project Profitability"},
			{"label": "Solar Lead Pipeline", "route": ["query-report", "Solar Lead Pipeline"], "report": "Solar Lead Pipeline"},
			{"label": "Solar Material Usage & Shortages", "route": ["query-report", "Solar Material Usage and Shortages"], "report": "Solar Material Usage and Shortages"},
			{"label": "Solar E-Way Bill Status", "route": ["query-report", "Solar E-Way Bill Status"], "report": "Solar E-Way Bill Status"},
			{"label": "Solar Installation Progress", "route": ["query-report", "Solar Installation Progress"], "report": "Solar Installation Progress"},
			{"label": "Solar Service & Warranty", "route": ["query-report", "Solar Service and Warranty History"], "report": "Solar Service and Warranty History"},
			{"label": "Stock Balance", "route": ["query-report", "Stock Balance"], "report": "Stock Balance"},
			{"label": "Sales Analytics", "route": ["query-report", "Sales Analytics"], "report": "Sales Analytics"},
			{"label": "Purchase Order Analysis", "route": ["query-report", "Purchase Order Analysis"], "report": "Purchase Order Analysis"},
			{"label": "Accounts Receivable", "route": ["query-report", "Accounts Receivable"], "report": "Accounts Receivable"},
			{"label": "Accounts Payable", "route": ["query-report", "Accounts Payable"], "report": "Accounts Payable"},
		],
	},
	{
		"key": "settings",
		"label": "Settings",
		"icon": "settings",
		"route": ["Form", "GST Settings"],
		"doctype": "GST Settings",
		"items": [
			{"label": "GST & E-Way Bill Settings", "route": ["Form", "GST Settings"], "doctype": "GST Settings"},
			{"label": "Company", "route": ["List", "Company"], "doctype": "Company"},
			{"label": "Roles", "route": ["List", "Role"], "doctype": "Role"},
		],
	},
]


def _can_read(doctype):
	return bool(frappe.db.exists("DocType", doctype) and frappe.has_permission(doctype, "read"))


def _get_default_company(company=None):
	if company and frappe.db.exists("Company", company):
		return company
	default_company = frappe.defaults.get_user_default("Company")
	if default_company and frappe.db.exists("Company", default_company):
		return default_company
	companies = frappe.get_list("Company", pluck="name", order_by="creation asc", limit=1)
	return companies[0] if companies else None


def _count_list(doctype, filters=None):
	if not _can_read(doctype):
		return None
	return len(frappe.get_list(doctype, filters=filters or {}, pluck="name", limit_page_length=0))


def _get_navigation_sections():
	sections = []
	for section in NAVIGATION_SECTIONS:
		permitted_items = []
		for item in section.get("items", []):
			dt = item.get("doctype")
			if dt and not _can_read(dt):
				continue
			permitted_items.append(item)

		if section.get("doctype") and not _can_read(section["doctype"]) and not permitted_items:
			continue

		sections.append({**section, "items": permitted_items})
	return sections


def _get_kpis(company):
	currency = frappe.db.get_value("Company", company, "default_currency") if company else "INR"
	company_filter = {"company": company} if company else {}

	active_leads = _count_list("Lead", {"status": ["not in", ["Converted", "Do Not Contact"]]})
	if frappe.db.has_column("Lead", "solar_stage"):
		new_enquiries = _count_list("Lead", {"solar_stage": ["in", ["New", "Contacted"]]})
	else:
		new_enquiries = _count_list("Lead", {"status": ["in", ["Lead", "Open"]]})

	confirmed_sales_count = None
	confirmed_sales_value = None
	if _can_read("Sales Order"):
		orders = frappe.get_list(
			"Sales Order",
			filters={"docstatus": 1, **company_filter},
			fields=["base_grand_total"],
			limit_page_length=0,
		)
		confirmed_sales_count = len(orders)
		confirmed_sales_value = sum(flt(o.base_grand_total) for o in orders)

	active_projects = _count_list("Solar Project", {"status": "Open", **company_filter})

	projects_under_installation = None
	if _can_read("Solar Project"):
		inst_projects = set()
		if frappe.db.has_column("Solar Project", "solar_project_stage"):
			inst_projects.update(
				frappe.get_list(
					"Solar Project",
					filters={"status": "Open", "solar_project_stage": "Installation In Progress", **company_filter},
					pluck="name",
					limit_page_length=0,
				)
			)
		if _can_read("Solar Installation"):
			inst_projects.update(
				frappe.get_list(
					"Solar Installation",
					filters={"stage": ["!=", "Customer handover"], "project": ["is", "set"]},
					pluck="project",
					limit_page_length=0,
				)
			)
		if _can_read("Task") and frappe.db.has_column("Task", "solar_project"):
			inst_projects.update(
				frappe.get_list(
					"Task",
					filters={
						"status": ["in", ["Open", "Working", "Pending Review", "Overdue"]],
						"solar_project": ["is", "set"],
						**company_filter,
					},
					pluck="solar_project",
					limit_page_length=0,
				)
			)
		if inst_projects:
			projects_under_installation = len(
				frappe.get_list(
					"Solar Project",
					filters={"name": ["in", list(inst_projects)], "status": "Open", **company_filter},
					pluck="name",
					limit_page_length=0,
				)
			)
		else:
			projects_under_installation = 0

	pending_installations = None
	if _can_read("Solar Installation") or _can_read("Task"):
		count_val = 0
		if _can_read("Solar Installation"):
			inst_filters = {"stage": ["!=", "Customer handover"]}
			if company:
				comp_projects = frappe.get_list("Solar Project", filters=company_filter, pluck="name", limit_page_length=0)
				inst_filters["project"] = ["in", comp_projects or ["__none__"]]
			count_val += len(frappe.get_list("Solar Installation", filters=inst_filters, pluck="name", limit_page_length=0))
		if _can_read("Task") and frappe.db.has_column("Task", "solar_project"):
			count_val += len(
				frappe.get_list(
					"Task",
					filters={
						"status": ["in", ["Open", "Working", "Pending Review", "Overdue"]],
						"solar_project": ["is", "set"],
						**company_filter,
					},
					pluck="name",
					limit_page_length=0,
				)
			)
		pending_installations = count_val

	inventory_valuation = None
	low_stock_materials = None
	if _can_read("Warehouse") and _can_read("Item"):
		warehouses = frappe.get_list(
			"Warehouse",
			filters={"is_group": 0, **company_filter},
			pluck="name",
			limit_page_length=0,
		)
		if warehouses:
			bins = frappe.get_all(
				"Bin",
				filters={"warehouse": ["in", warehouses]},
				fields=["item_code", "warehouse", "actual_qty", "stock_value"],
			)
			inventory_valuation = sum(flt(b.stock_value) for b in bins)
			reorders = {
				(r.parent, r.warehouse): flt(r.warehouse_reorder_level)
				for r in frappe.get_all(
					"Item Reorder",
					filters={"warehouse": ["in", warehouses]},
					fields=["parent", "warehouse", "warehouse_reorder_level"],
				)
			}
			low_stock_materials = sum(
				1
				for b in bins
				if flt(b.actual_qty) <= reorders.get((b.item_code, b.warehouse), 0)
				and (flt(b.actual_qty) <= 0 or (b.item_code, b.warehouse) in reorders)
			)
		else:
			inventory_valuation = 0.0
			low_stock_materials = 0

	pending_purchase_orders = _count_list(
		"Purchase Order",
		{"docstatus": 1, "status": ["in", ["To Receive and Bill", "To Receive", "To Bill"]], **company_filter},
	)

	pending_deliveries = _count_list(
		"Sales Order",
		{"docstatus": 1, "per_delivered": ["<", 100], "status": ["not in", ["Closed", "Completed", "Cancelled"]], **company_filter},
	)

	ewaybills_attention = None
	if _can_read("Solar E-Way Bill") or (_can_read("e-Waybill Log") and _can_read("Delivery Note")):
		soon = add_days(now_datetime(), 1)
		attention_count = 0
		covered_dns = set()
		if _can_read("Solar E-Way Bill"):
			sewb_rows = frappe.get_list(
				"Solar E-Way Bill",
				filters=company_filter,
				fields=["name", "status", "valid_upto", "delivery_note"],
				limit_page_length=0,
			)
			for r in sewb_rows:
				if r.delivery_note and r.status not in ("Cancelled", "Failed"):
					covered_dns.add(r.delivery_note)
				if r.status in ("Draft", "Validated", "Ready for Generation", "Failed", "Expired"):
					attention_count += 1
				elif r.status in ("Generated", "In Transit", "Extended") and r.valid_upto and r.valid_upto <= soon:
					attention_count += 1
		if _can_read("e-Waybill Log"):
			attention_count += len(
				frappe.get_list(
					"e-Waybill Log",
					filters={"is_cancelled": 0, "valid_upto": ["<=", soon]},
					pluck="name",
					limit_page_length=0,
				)
			)
		if _can_read("Delivery Note"):
			threshold = flt(frappe.db.get_single_value("GST Settings", "e_waybill_threshold") or 50000)
			missing_dn = frappe.get_list(
				"Delivery Note",
				filters={
					"docstatus": 1,
					"ewaybill": ["in", ["", None]],
					"base_grand_total": [">=", threshold],
					**company_filter,
				},
				pluck="name",
				limit_page_length=0,
			)
			attention_count += sum(1 for dn in missing_dn if dn not in covered_dns)
		ewaybills_attention = attention_count

	service_requests = _count_list("Issue", {"status": ["in", ["Open", "Replied", "On Hold"]]})

	revenue_total = None
	outstanding_payments = None
	if _can_read("Sales Invoice"):
		invoices = frappe.get_list(
			"Sales Invoice",
			filters={"docstatus": 1, **company_filter},
			fields=["base_grand_total", "outstanding_amount"],
			limit_page_length=0,
		)
		revenue_total = sum(flt(inv.base_grand_total) for inv in invoices)
		outstanding_payments = sum(flt(inv.outstanding_amount) for inv in invoices)

	return {
		"currency": currency,
		"active_leads": active_leads,
		"new_enquiries": new_enquiries,
		"confirmed_sales_count": confirmed_sales_count,
		"confirmed_sales_value": confirmed_sales_value,
		"active_projects": active_projects,
		"projects_under_installation": projects_under_installation,
		"pending_installations": pending_installations,
		"inventory_valuation": inventory_valuation,
		"low_stock_materials": low_stock_materials,
		"pending_purchase_orders": pending_purchase_orders,
		"pending_deliveries": pending_deliveries,
		"ewaybills_attention": ewaybills_attention,
		"service_requests": service_requests,
		"revenue_total": revenue_total,
		"outstanding_payments": outstanding_payments,
	}


def _group_counts(doctype, fieldname, filters=None):
	if not _can_read(doctype):
		return {"labels": [], "values": []}
	rows = frappe.get_list(
		doctype,
		filters=filters or {},
		fields=[fieldname],
		limit_page_length=0,
	)
	counts = {}
	for row in rows:
		key = row.get(fieldname) or _("Unassigned")
		counts[key] = counts.get(key, 0) + 1
	return {"labels": list(counts.keys()), "values": list(counts.values())}


def _get_monthly_sales(company):
	if not _can_read("Sales Order"):
		return {"labels": [], "values": []}

	today = getdate(nowdate())
	month_keys = []
	for offset in range(5, -1, -1):
		dt = add_months(today, -offset)
		month_keys.append(dt.strftime("%Y-%m"))

	start_date = f"{month_keys[0]}-01"
	filters = {"docstatus": 1, "transaction_date": [">=", start_date]}
	if company:
		filters["company"] = company

	orders = frappe.get_list(
		"Sales Order",
		filters=filters,
		fields=["transaction_date", "base_grand_total"],
		limit_page_length=0,
	)
	totals = {k: 0.0 for k in month_keys}
	for order in orders:
		key = getdate(order.transaction_date).strftime("%Y-%m")
		if key in totals:
			totals[key] += flt(order.base_grand_total)

	return {"labels": month_keys, "values": [totals[k] for k in month_keys]}


def _get_recent_activities(company):
	sources = [
		("Lead", "lead_name", "status", {}),
		("Quotation", "party_name", "status", {"company": company} if company else {}),
		("Sales Order", "customer_name", "status", {"company": company} if company else {}),
		("Solar Project", "project_name", "status", {"company": company} if company else {}),
		("Purchase Order", "supplier_name", "status", {"company": company} if company else {}),
		("Delivery Note", "customer_name", "status", {"company": company} if company else {}),
		("Issue", "subject", "status", {}),
	]
	items = []
	for dt, title_field, status_field, filters in sources:
		if not _can_read(dt):
			continue
		rows = frappe.get_list(
			dt,
			filters=filters,
			fields=["name", title_field, status_field, "modified"],
			order_by="modified desc",
			limit=3,
		)
		for row in rows:
			items.append(
				{
					"doctype": dt,
					"name": row.name,
					"title": row.get(title_field) or row.name,
					"status": row.get(status_field) or "",
					"modified": str(row.modified),
				}
			)
	items.sort(key=lambda x: x["modified"], reverse=True)
	return items[:8]


def _get_upcoming_tasks(company):
	if not _can_read("Task") or not frappe.db.has_column("Task", "solar_project"):
		return []
	filters = {
		"status": ["in", ["Open", "Working", "Pending Review", "Overdue"]],
		"solar_project": ["is", "set"],
	}
	if company:
		filters["company"] = company
	return frappe.get_list(
		"Task",
		filters=filters,
		fields=["name", "subject", "solar_project as project", "status", "priority", "exp_end_date", "progress"],
		order_by="exp_end_date asc, modified desc",
		limit=6,
	)


def _get_alerts(company, kpis):
	alerts = []
	if _can_read("GST Settings"):
		gs = frappe.get_single("GST Settings")
		if not (getattr(gs, "credentials", None) or []):
			alerts.append(
				{
					"severity": "warning",
					"title": _("India Compliance API Credentials Not Configured"),
					"detail": _("E-Way Bill generation requires GSP credentials in GST Settings; Demo Mode simulation should be used for demonstrations."),
					"route": ["Form", "GST Settings"],
				}
			)

	if company and _can_read("Company"):
		gstin = frappe.db.get_value("Company", company, "gstin")
		if not gstin:
			alerts.append(
				{
					"severity": "info",
					"title": _("Company GSTIN Not Set on {0}").format(company),
					"detail": _("Configure legal GSTIN before generating live GST/E-Way Bill documents."),
					"route": ["Form", "Company", company],
				}
			)

	if _can_read("Task") and frappe.db.has_column("Task", "solar_project"):
		overdue_filters = {"status": "Overdue", "solar_project": ["is", "set"]}
		if company:
			overdue_filters["company"] = company
		overdue_count = len(frappe.get_list("Task", filters=overdue_filters, pluck="name", limit_page_length=0))
		if overdue_count:
			alerts.append(
				{
					"severity": "danger",
					"title": _("{0} Overdue Task(s)").format(overdue_count),
					"detail": _("Review delayed project/installation tasks."),
					"route": ["List", "Task", {"status": "Overdue"}],
				}
			)

	if kpis.get("low_stock_materials"):
		alerts.append(
			{
				"severity": "warning",
				"title": _("{0} Low-Stock Warehouse Item(s)").format(kpis["low_stock_materials"]),
				"detail": _("Stock is at or below reorder threshold."),
				"route": ["query-report", "Stock Balance"],
			}
		)

	if kpis.get("service_requests"):
		alerts.append(
			{
				"severity": "info",
				"title": _("{0} Open Service Request(s)").format(kpis["service_requests"]),
				"detail": _("Customer service issues awaiting resolution."),
				"route": ["List", "Issue", {"status": ["in", ["Open", "Replied", "On Hold"]]}],
			}
		)

	return alerts


@frappe.whitelist()
def get_executive_dashboard(company=None):
	"""Return permission-aware live KPIs, charts, activities, tasks, alerts, and navigation."""
	require_suryasakti_access()
	resolved_company = _get_default_company(company)
	company_filter = {"company": resolved_company} if resolved_company else {}

	kpis = _get_kpis(resolved_company)
	return {
		"company": resolved_company,
		"user": frappe.session.user,
		"user_fullname": frappe.utils.get_fullname(frappe.session.user),
		"kpis": kpis,
		"charts": {
			"monthly_sales": _get_monthly_sales(resolved_company),
			"project_status": _group_counts("Solar Project", "status", company_filter),
			"lead_conversion": _group_counts("Lead", "status"),
			"installation_progress": (
				_group_counts("Task", "status", {"solar_project": ["is", "set"], **company_filter})
				if frappe.db.has_column("Task", "solar_project")
				and _count_list("Task", {"solar_project": ["is", "set"], **company_filter})
				else _group_counts("Solar Installation", "stage")
			),
		},
		"recent_activities": _get_recent_activities(resolved_company),
		"upcoming_tasks": _get_upcoming_tasks(resolved_company),
		"alerts": _get_alerts(resolved_company, kpis),
		"navigation": _get_navigation_sections(),
	}
