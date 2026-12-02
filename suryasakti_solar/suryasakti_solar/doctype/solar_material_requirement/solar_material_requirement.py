import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, nowdate


class SolarMaterialRequirement(Document):
	"""Project-linked Solar Material Requirement tracking live stock, POs, issues, and shortages."""

	def validate(self):
		"""Validate solar project linkage, item uniqueness, positive quantities, and recalculate stock."""
		if not self.project or not frappe.db.exists("Solar Project", self.project):
			frappe.throw(_("A valid Solar Project is required."))

		if not self.company:
			self.company = frappe.db.get_value("Solar Project", self.project, "company")

		seen_items = set()
		for row in self.items or []:
			if flt(row.required_qty) <= 0:
				frappe.throw(_("Row #{0}: Required Qty must be greater than 0.").format(row.idx))
			if row.item_code in seen_items:
				frappe.throw(_("Duplicate item {0} in Required Materials.").format(row.item_code))
			seen_items.add(row.item_code)

		self.recalculate_stock_and_shortages()

	def recalculate_stock_and_shortages(self):
		"""Compute available, reserved, ordered, issued, pending, and shortage qty from real records."""
		item_codes = [r.item_code for r in (self.items or []) if r.item_code]
		if not item_codes:
			self.status = "Draft"
			return

		bins = self._get_bin_totals(item_codes)
		ordered_map = self._get_project_po_pending(item_codes)
		issued_map = self._get_project_issued(item_codes)

		all_issued = True
		any_shortage = False
		any_ordered = False

		for row in self.items:
			b = bins.get(row.item_code, {})
			available = flt(b.get("actual_qty"))
			reserved = flt(b.get("reserved_qty"))
			ordered = flt(ordered_map.get(row.item_code))
			issued = flt(issued_map.get(row.item_code))

			free_available = max(0.0, available - reserved)
			pending = max(0.0, flt(row.required_qty) - issued)
			shortage = max(0.0, pending - free_available - ordered)

			row.available_qty = available
			row.reserved_qty = reserved
			row.ordered_qty = ordered
			row.issued_qty = issued
			row.pending_qty = pending
			row.shortage_qty = shortage

			if pending == 0:
				row.procurement_status = "Issued"
			elif shortage == 0 and free_available >= pending:
				row.procurement_status = "Available"
				all_issued = False
			elif ordered > 0:
				row.procurement_status = "Partially Ordered"
				all_issued = False
				any_ordered = True
				if shortage > 0:
					any_shortage = True
			else:
				row.procurement_status = "Shortage"
				all_issued = False
				any_shortage = True

		if all_issued:
			self.status = "Issued"
		elif any_shortage and any_ordered:
			self.status = "Procurement In Progress"
		elif any_shortage:
			self.status = "Shortage Pending"
		elif any_ordered:
			self.status = "Procurement In Progress"
		else:
			self.status = "Materials Ready"

	def _get_bin_totals(self, item_codes):
		if self.warehouse:
			warehouses = [self.warehouse]
		elif self.company:
			warehouses = frappe.get_all(
				"Warehouse", filters={"company": self.company, "is_group": 0}, pluck="name"
			)
		else:
			warehouses = frappe.get_all("Warehouse", filters={"is_group": 0}, pluck="name")

		if not warehouses:
			return {}

		rows = frappe.get_all(
			"Bin",
			filters={"item_code": ["in", item_codes], "warehouse": ["in", warehouses]},
			fields=["item_code", "actual_qty", "reserved_qty"],
		)
		totals = {}
		for r in rows:
			entry = totals.setdefault(r.item_code, {"actual_qty": 0.0, "reserved_qty": 0.0})
			entry["actual_qty"] += flt(r.actual_qty)
			entry["reserved_qty"] += flt(r.reserved_qty)
		return totals

	def _get_project_po_pending(self, item_codes):
		rows = frappe.db.sql(
			"""
			SELECT poi.item_code, SUM(GREATEST(0, poi.qty - poi.received_qty)) AS pending_qty
			FROM `tabPurchase Order Item` poi
			INNER JOIN `tabPurchase Order` po ON po.name = poi.parent
			WHERE po.docstatus = 1
			  AND po.status NOT IN ('Closed', 'Completed', 'Cancelled')
			  AND (po.solar_project = %s OR poi.solar_project = %s)
			  AND poi.item_code IN %s
			GROUP BY poi.item_code
			""",
			(self.project, self.project, tuple(item_codes)),
			as_dict=True,
		)
		return {r.item_code: flt(r.pending_qty) for r in rows}

	def _get_project_issued(self, item_codes):
		rows = frappe.db.sql(
			"""
			SELECT sed.item_code, SUM(sed.qty) AS issued_qty
			FROM `tabStock Entry Detail` sed
			INNER JOIN `tabStock Entry` se ON se.name = sed.parent
			WHERE se.docstatus = 1
			  AND se.purpose IN ('Material Issue', 'Material Transfer')
			  AND se.solar_project = %s
			  AND sed.item_code IN %s
			GROUP BY sed.item_code
			""",
			(self.project, tuple(item_codes)),
			as_dict=True,
		)
		return {r.item_code: flt(r.issued_qty) for r in rows}


@frappe.whitelist()
def recalculate_requirements(mrp_name):
	"""Refresh live stock, ordered, issued, and shortage calculations."""
	doc = frappe.get_doc("Solar Material Requirement", mrp_name)
	doc.check_permission("write")
	doc.save()
	return doc.as_dict()


@frappe.whitelist()
def populate_from_bom_or_sales_order(mrp_name):
	"""Populate required items from linked BOM or Sales Order stock items."""
	doc = frappe.get_doc("Solar Material Requirement", mrp_name)
	doc.check_permission("write")

	items_to_add = {}
	if doc.bom:
		bom = frappe.get_doc("BOM", doc.bom)
		for b_item in bom.items:
			items_to_add[b_item.item_code] = items_to_add.get(b_item.item_code, 0.0) + flt(b_item.qty)
	elif doc.sales_order:
		so = frappe.get_doc("Sales Order", doc.sales_order)
		for so_item in so.items:
			if frappe.db.get_value("Item", so_item.item_code, "is_stock_item"):
				items_to_add[so_item.item_code] = items_to_add.get(so_item.item_code, 0.0) + flt(so_item.qty)
	else:
		frappe.throw(_("Select a BOM or Sales Order before loading items."))

	if not items_to_add:
		frappe.throw(_("No stock items found on the selected BOM or Sales Order."))

	doc.set("items", [])
	for item_code, qty in items_to_add.items():
		doc.append("items", {"item_code": item_code, "required_qty": qty})
	doc.save()
	return doc.as_dict()


@frappe.whitelist()
def make_material_request(mrp_name):
	"""Create a draft Purchase Material Request for items with shortage_qty > 0."""
	doc = frappe.get_doc("Solar Material Requirement", mrp_name)
	doc.check_permission("read")
	frappe.has_permission("Material Request", "create", throw=True)

	doc.recalculate_stock_and_shortages()
	shortage_rows = [r for r in doc.items if flt(r.shortage_qty) > 0]
	if not shortage_rows:
		frappe.throw(_("No item shortages found to request."))

	target_wh = doc.warehouse or frappe.db.get_value(
		"Warehouse", {"company": doc.company, "is_group": 0}, "name"
	)
	mr = frappe.get_doc(
		{
			"doctype": "Material Request",
			"material_request_type": "Purchase",
			"company": doc.company,
			"solar_project": doc.project,
			"transaction_date": nowdate(),
			"schedule_date": doc.required_by_date or nowdate(),
			"items": [
				{
					"item_code": r.item_code,
					"qty": flt(r.shortage_qty),
					"warehouse": target_wh,
					"solar_project": doc.project,
					"schedule_date": doc.required_by_date or nowdate(),
				}
				for r in shortage_rows
			],
		}
	).insert()
	return {"material_request": mr.name}


@frappe.whitelist()
def make_purchase_order(mrp_name, supplier):
	"""Create a draft Purchase Order for shortage items against the chosen Supplier."""
	doc = frappe.get_doc("Solar Material Requirement", mrp_name)
	doc.check_permission("read")
	frappe.has_permission("Purchase Order", "create", throw=True)

	if not supplier or not frappe.db.exists("Supplier", supplier):
		frappe.throw(_("Please select a valid Supplier."))

	doc.recalculate_stock_and_shortages()
	shortage_rows = [r for r in doc.items if flt(r.shortage_qty) > 0]
	if not shortage_rows:
		frappe.throw(_("No item shortages found to order."))

	target_wh = doc.warehouse or frappe.db.get_value(
		"Warehouse", {"company": doc.company, "is_group": 0}, "name"
	)
	po = frappe.get_doc(
		{
			"doctype": "Purchase Order",
			"supplier": supplier,
			"company": doc.company,
			"solar_project": doc.project,
			"transaction_date": nowdate(),
			"schedule_date": doc.required_by_date or nowdate(),
			"items": [
				{
					"item_code": r.item_code,
					"qty": flt(r.shortage_qty),
					"warehouse": target_wh,
					"solar_project": doc.project,
					"schedule_date": doc.required_by_date or nowdate(),
				}
				for r in shortage_rows
			],
		}
	).insert()
	return {"purchase_order": po.name}


@frappe.whitelist()
def make_material_issue(mrp_name):
	"""Create a draft Material Issue Stock Entry for pending items available in warehouse."""
	doc = frappe.get_doc("Solar Material Requirement", mrp_name)
	doc.check_permission("read")
	frappe.has_permission("Stock Entry", "create", throw=True)

	doc.recalculate_stock_and_shortages()
	issuable_rows = [
		r
		for r in doc.items
		if flt(r.pending_qty) > 0 and max(0.0, flt(r.available_qty) - flt(r.reserved_qty)) > 0
	]
	if not issuable_rows:
		frappe.throw(_("No available pending quantities ready to issue."))

	source_wh = doc.warehouse or frappe.db.get_value(
		"Warehouse", {"company": doc.company, "is_group": 0}, "name"
	)
	se = frappe.get_doc(
		{
			"doctype": "Stock Entry",
			"stock_entry_type": "Material Issue",
			"company": doc.company,
			"solar_project": doc.project,
			"posting_date": nowdate(),
			"items": [
				{
					"item_code": r.item_code,
					"qty": min(flt(r.pending_qty), max(0.0, flt(r.available_qty) - flt(r.reserved_qty))),
					"s_warehouse": source_wh,
				}
				for r in issuable_rows
			],
		}
	).insert()
	return {"stock_entry": se.name}
