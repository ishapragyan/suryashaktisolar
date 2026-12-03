from dataclasses import dataclass

import frappe
from frappe import _

from suryasakti_solar.setup.inventory import ensure_solar_item_groups_and_warehouses


@dataclass(frozen=True)
class SolarCompanyContext:
	"""Resolved default company and ERPNext master context for the active site."""

	company: str
	abbr: str
	warehouse: str
	cash_account: str | None
	customer_group: str
	supplier_group: str
	territory: str


def _first_leaf_or_default(doctype, preferred, fallback):
	if preferred and frappe.db.exists(doctype, preferred):
		return preferred
	leaf = frappe.db.get_value(doctype, {"is_group": 0}, "name")
	if leaf:
		return leaf
	if fallback and frappe.db.exists(doctype, fallback):
		return fallback
	return frappe.db.get_value(doctype, {}, "name") or fallback


def _resolve_company_name(company=None, create_if_missing=False):
	if company and frappe.db.exists("Company", company):
		return company

	for candidate in (
		frappe.defaults.get_user_default("Company"),
		frappe.defaults.get_global_default("company"),
		frappe.db.get_value("Company", {}, "name", order_by="creation asc"),
	):
		if candidate and frappe.db.exists("Company", candidate):
			return candidate

	if not create_if_missing:
		frappe.throw(_("No Company found on this site. Please complete site setup first."))

	doc = frappe.get_doc(
		{
			"doctype": "Company",
			"company_name": "_Test Solar Energy Pvt Ltd",
			"abbr": "TSE",
			"default_currency": "INR",
			"country": "India",
		}
	).insert(ignore_permissions=True)
	ensure_solar_item_groups_and_warehouses()
	return doc.name


def get_company_context(company=None, create_if_missing=False) -> SolarCompanyContext:
	"""Return active Company, main warehouse, cash/bank account, and leaf party groups."""
	company_name = _resolve_company_name(company=company, create_if_missing=create_if_missing)
	abbr = frappe.db.get_value("Company", company_name, "abbr") or ""

	preferred_wh = f"Main Warehouse - {abbr}" if abbr else None
	warehouse = preferred_wh if (preferred_wh and frappe.db.exists("Warehouse", preferred_wh)) else None
	if not warehouse:
		warehouse = frappe.db.get_value("Warehouse", {"company": company_name, "is_group": 0}, "name")
	if not warehouse:
		ensure_solar_item_groups_and_warehouses()
		warehouse = (
			(preferred_wh if (preferred_wh and frappe.db.exists("Warehouse", preferred_wh)) else None)
			or frappe.db.get_value("Warehouse", {"company": company_name, "is_group": 0}, "name")
		)
	if not warehouse:
		frappe.throw(_("No non-group Warehouse found for Company {0}.").format(company_name))

	cash_account = (
		frappe.db.get_value("Account", {"company": company_name, "account_type": "Cash", "is_group": 0}, "name")
		or frappe.db.get_value("Account", {"company": company_name, "account_type": "Bank", "is_group": 0}, "name")
	)

	return SolarCompanyContext(
		company=company_name,
		abbr=abbr,
		warehouse=warehouse,
		cash_account=cash_account,
		customer_group=_first_leaf_or_default("Customer Group", "Commercial", "All Customer Groups"),
		supplier_group=_first_leaf_or_default("Supplier Group", "Electrical", "All Supplier Groups"),
		territory=_first_leaf_or_default("Territory", "India", "All Territories"),
	)


def ensure_sample_customer(customer_name="_Test Solar Customer", ctx=None):
	"""Return an existing Customer name or create one using resolved site groups."""
	existing = frappe.db.get_value("Customer", {"customer_name": customer_name}, "name")
	if existing:
		return existing
	any_existing = frappe.db.get_value("Customer", {}, "name")
	if any_existing:
		return any_existing
	ctx = ctx or get_company_context(create_if_missing=True)
	return (
		frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": customer_name,
				"customer_group": ctx.customer_group,
				"territory": ctx.territory,
			}
		)
		.insert(ignore_permissions=True)
		.name
	)
