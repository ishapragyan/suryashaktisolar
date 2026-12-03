import json

import frappe
from frappe.utils import flt

CUSTOM_SOLAR_DOCTYPES = (
	"Solar Site Survey",
	"Solar Material Requirement",
	"Solar Installation",
	"Installation Inspection",
	"Solar Commissioning",
	"Solar Handover",
	"Solar E-Way Bill",
	"Solar Service Visit",
)

ERPNEXT_TRANSACTION_DOCTYPES = (
	("Quotation", "solar_project"),
	("Sales Order", "project"),
	("Purchase Order", "project"),
	("Purchase Order Item", "project"),
	("Purchase Receipt", "project"),
	("Material Request", "project"),
	("Material Request Item", "project"),
	("Stock Entry", "project"),
	("Delivery Note", "project"),
	("Sales Invoice", "project"),
	("Purchase Invoice", "project"),
	("Payment Entry", "project"),
	("Task", "project"),
	("Issue", "project"),
)


def _discover_solar_legacy_projects():
	"""Find all standard ERPNext Project IDs currently referenced by Suryasakti Solar records."""
	candidate_ids = set()

	for dt in CUSTOM_SOLAR_DOCTYPES:
		if frappe.db.exists("DocType", dt):
			for name in frappe.get_all(dt, filters={"project": ["is", "set"]}, pluck="project"):
				if frappe.db.exists("Project", name):
					candidate_ids.add(name)

	if frappe.db.has_column("Quotation", "solar_project"):
		for name in frappe.get_all("Quotation", filters={"solar_project": ["is", "set"]}, pluck="solar_project"):
			if frappe.db.exists("Project", name):
				candidate_ids.add(name)

	for extra in ("PROJ-0002", "PROJ-0003"):
		if frappe.db.exists("Project", extra):
			has_solar_cust = frappe.db.get_value("Project", extra, "customer")
			has_solar_stage = (
				frappe.db.get_value("Project", extra, "solar_project_stage")
				if frappe.db.has_column("Project", "solar_project_stage")
				else None
			)
			if has_solar_cust or has_solar_stage:
				candidate_ids.add(extra)

	return sorted(candidate_ids)


def _find_purchase_orders_via_items(old_project):
	"""Return Purchase Order names whose header project or item.project matches old_project."""
	po_names = set(frappe.get_all("Purchase Order", filters={"project": old_project}, pluck="name"))
	po_names.update(
		frappe.get_all("Purchase Order Item", filters={"project": old_project}, pluck="parent", distinct=True)
	)
	return sorted(po_names)


def _find_material_requests_via_items(old_project):
	"""Return Material Request names whose header project or item.project matches old_project."""
	mr_names = set()
	if frappe.db.has_column("Material Request", "project"):
		mr_names.update(frappe.get_all("Material Request", filters={"project": old_project}, pluck="name"))
	mr_names.update(
		frappe.get_all("Material Request Item", filters={"project": old_project}, pluck="parent", distinct=True)
	)
	return sorted(mr_names)


def _collect_linked_records(old_project):
	"""Collect every custom Solar record and ERPNext transaction currently referencing old_project."""
	records = {"custom_solar_doctypes": {}, "erpnext_transactions": {}}

	for dt in CUSTOM_SOLAR_DOCTYPES:
		if not frappe.db.exists("DocType", dt):
			continue
		rows = frappe.get_all(dt, filters={"project": old_project}, pluck="name")
		if rows:
			records["custom_solar_doctypes"][dt] = rows

	for dt, source_field in ERPNEXT_TRANSACTION_DOCTYPES:
		if dt == "Purchase Order":
			rows = _find_purchase_orders_via_items(old_project)
		elif dt == "Material Request":
			rows = _find_material_requests_via_items(old_project)
		elif frappe.db.has_column(dt, source_field):
			rows = frappe.get_all(dt, filters={source_field: old_project}, pluck="name")
		else:
			rows = []
		if rows:
			records["erpnext_transactions"][dt] = rows

	return records


def _map_status(old_proj):
	raw = (old_proj.get("status") or "Open").strip()
	if raw in ("Open", "Completed", "Cancelled", "On Hold"):
		return raw
	return "Open"


def _create_or_get_solar_project(old_proj_name, dry_run=True):
	"""Create (or reuse) a Solar Project corresponding to old ERPNext Project."""
	existing = frappe.db.get_value("Solar Project", {"legacy_erpnext_project": old_proj_name}, "name")
	if existing:
		return existing, False

	old_proj = frappe.db.get_value("Project", old_proj_name, "*", as_dict=True)
	if not old_proj:
		return None, False

	city = ""
	if old_proj.get("site_address"):
		city = frappe.db.get_value("Address", old_proj.get("site_address"), "city") or ""

	if dry_run:
		return f"[PLANNED FOR {old_proj_name}]", True

	sp = frappe.get_doc(
		{
			"doctype": "Solar Project",
			"project_name": old_proj.get("project_name") or old_proj_name,
			"customer": old_proj.get("customer"),
			"company": old_proj.get("company"),
			"status": _map_status(old_proj),
			"solar_project_stage": old_proj.get("solar_project_stage") or "Planning",
			"percent_complete": flt(old_proj.get("percent_complete")),
			"system_capacity_kw": flt(old_proj.get("system_capacity_kw")),
			"project_manager": old_proj.get("project_manager"),
			"expected_start_date": old_proj.get("expected_start_date"),
			"expected_end_date": old_proj.get("expected_end_date"),
			"actual_end_date": old_proj.get("actual_end_date"),
			"estimated_costing": flt(old_proj.get("estimated_costing")),
			"sales_order": old_proj.get("sales_order"),
			"quotation": old_proj.get("quotation"),
			"solar_site_survey": old_proj.get("solar_site_survey"),
			"site_address": old_proj.get("site_address"),
			"project_location": city,
			"description": old_proj.get("notes") or "",
			"legacy_erpnext_project": old_proj_name,
		}
	)
	sp.insert(ignore_permissions=True)
	return sp.name, True


@frappe.whitelist()
def migrate_to_solar_projects(dry_run=True):
	"""Idempotently migrate Suryasakti Project references to Solar Project and solar_project fields.

	Preserves standard ERPNext `Project` rows (`PROJ-0001`, `PROJ-0002`, `PROJ-0003`) and preserves
	existing standard `project` values on all submitted ERPNext transactions.
	"""
	if isinstance(dry_run, str):
		dry_run = dry_run.lower() in ("1", "true", "yes")

	legacy_projects = _discover_solar_legacy_projects()
	report = {
		"dry_run": bool(dry_run),
		"project_mappings": [],
		"summary": {
			"projects_discovered": len(legacy_projects),
			"solar_projects_created": 0,
			"custom_solar_records_updated": 0,
			"erpnext_transactions_updated": 0,
		},
	}

	for old_proj_name in legacy_projects:
		old_proj_info = frappe.db.get_value(
			"Project", old_proj_name, ["project_name", "customer", "company", "status"], as_dict=True
		)
		linked = _collect_linked_records(old_proj_name)
		target_sp, created = _create_or_get_solar_project(old_proj_name, dry_run=dry_run)
		if created:
			report["summary"]["solar_projects_created"] += 1

		entry = {
			"old_erpnext_project": old_proj_name,
			"old_project_name": old_proj_info.get("project_name") if old_proj_info else "",
			"customer": old_proj_info.get("customer") if old_proj_info else "",
			"new_solar_project": target_sp,
			"created_new_solar_project": bool(created),
			"before": linked,
			"updates_applied": {"custom_solar_doctypes": {}, "erpnext_transactions": {}},
		}

		for dt, docnames in linked["custom_solar_doctypes"].items():
			updated = []
			for dn in docnames:
				cur = frappe.db.get_value(dt, dn, "project")
				if cur != target_sp:
					if not dry_run:
						frappe.db.set_value(dt, dn, "project", target_sp, update_modified=False)
					updated.append({"name": dn, "from": cur, "to": target_sp})
					report["summary"]["custom_solar_records_updated"] += 1
			if updated:
				entry["updates_applied"]["custom_solar_doctypes"][dt] = updated

		for dt, docnames in linked["erpnext_transactions"].items():
			if not frappe.db.has_column(dt, "solar_project"):
				continue
			updated = []
			for dn in docnames:
				cur = frappe.db.get_value(dt, dn, "solar_project")
				if cur != target_sp:
					if not dry_run:
						frappe.db.set_value(dt, dn, "solar_project", target_sp, update_modified=False)
					updated.append({"name": dn, "solar_project_from": cur, "solar_project_to": target_sp})
					report["summary"]["erpnext_transactions_updated"] += 1
			if updated:
				entry["updates_applied"]["erpnext_transactions"][dt] = updated

		# Also backfill solar_project on Payment Entries paid against migrated Sales/Purchase Invoices
		if not dry_run and frappe.db.has_column("Payment Entry", "solar_project"):
			inv_names = linked["erpnext_transactions"].get("Sales Invoice", []) + linked[
				"erpnext_transactions"
			].get("Purchase Invoice", [])
			if inv_names:
				pe_names = frappe.get_all(
					"Payment Entry Reference",
					filters={"reference_name": ["in", inv_names]},
					pluck="parent",
					distinct=True,
				)
				pe_updated = entry["updates_applied"]["erpnext_transactions"].setdefault("Payment Entry", [])
				already_recorded = {u["name"] for u in pe_updated}
				for pe_name in pe_names:
					cur = frappe.db.get_value("Payment Entry", pe_name, "solar_project")
					if cur != target_sp:
						frappe.db.set_value("Payment Entry", pe_name, "solar_project", target_sp, update_modified=False)
						if pe_name not in already_recorded:
							pe_updated.append({"name": pe_name, "solar_project_from": cur, "solar_project_to": target_sp})
							report["summary"]["erpnext_transactions_updated"] += 1
				if not pe_updated:
					entry["updates_applied"]["erpnext_transactions"].pop("Payment Entry", None)

		report["project_mappings"].append(entry)

	if not dry_run and not getattr(frappe.flags, "in_test", False):
		frappe.db.commit()

	return report


if __name__ == "__main__":
	import argparse
	import os
	import sys
	from pathlib import Path

	bench_dir = Path(__file__).resolve().parents[4]
	sites_dir = bench_dir / "sites"
	current_site_file = sites_dir / "currentsite.txt"
	default_site = current_site_file.read_text().strip() if current_site_file.exists() else None

	parser = argparse.ArgumentParser(description="Migrate Suryasakti Project links to Solar Project.")
	parser.add_argument("--site", default=default_site, required=default_site is None)
	parser.add_argument("--dry-run", action="store_true", help="Preview migration without writing to DB.")
	parser.add_argument("--execute", action="store_true", help="Apply migration to DB.")
	args = parser.parse_args()

	dry_run_mode = not args.execute or args.dry_run
	sys.path.insert(0, str(bench_dir / "apps" / "frappe"))
	os.chdir(sites_dir)
	frappe.init(site=args.site, sites_path=".")
	frappe.connect()
	try:
		result = migrate_to_solar_projects(dry_run=dry_run_mode)
		print(json.dumps(result, indent=2, default=str))
	finally:
		frappe.destroy()
