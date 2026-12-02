import json

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, cint, flt, now_datetime

from suryasakti_solar.api.permissions import require_suryasakti_access

EWB_ACTION_ROLES = frozenset(
	{"Logistics Executive", "Accounts Manager", "ERP Administrator", "System Manager"}
)


def has_live_india_compliance_credentials(company=None):
	"""Return (is_ready, reason) checking GST Settings credentials and company GSTIN."""
	if not frappe.db.exists("DocType", "GST Settings"):
		return False, _("India Compliance GST Settings is not installed.")
	gs = frappe.get_single("GST Settings")
	if not cint(getattr(gs, "enable_api", 0)) or not cint(getattr(gs, "enable_e_waybill", 0)):
		return False, _("E-Way Bill API is disabled in GST Settings.")
	if not (getattr(gs, "credentials", None) or []):
		return False, _("No GSP/NIC API credentials are configured in GST Settings.")
	if company and not frappe.db.get_value("Company", company, "gstin"):
		return False, _("Company {0} does not have a GSTIN configured.").format(company)
	return True, ""


class SolarEWayBill(Document):
	"""Logistics & E-Way Bill companion record linked to Delivery Note / Invoice / Project."""

	def validate(self):
		"""Populate source transaction details, enforce uniqueness, and validate transport inputs."""
		self._populate_from_source_document()
		self._prevent_duplicate_active_ewb()

		if flt(self.transaction_value) < 0:
			frappe.throw(_("Transaction Value cannot be negative."))
		if self.distance_km is not None and cint(self.distance_km) < 0:
			frappe.throw(_("Approximate Distance (km) cannot be negative."))

	def _populate_from_source_document(self):
		"""Fetch party, project, GSTIN, address, HSN summary, and transport fields without re-entry."""
		if self.delivery_note and frappe.db.exists("Delivery Note", self.delivery_note):
			dn = frappe.get_doc("Delivery Note", self.delivery_note)
			self.company = self.company or dn.company
			self.project = self.project or dn.get("solar_project")
			self.party_type = "Customer"
			self.party = dn.customer
			self.party_name = dn.customer_name
			self.document_number = self.document_number or dn.name
			self.document_date = self.document_date or dn.posting_date
			if not self.transaction_value:
				self.transaction_value = flt(dn.base_grand_total)
			self.supply_type = "Outward"
			self.supplier_gstin = self.supplier_gstin or dn.get("company_gstin") or frappe.db.get_value("Company", dn.company, "gstin")
			self.recipient_gstin = self.recipient_gstin or dn.get("billing_address_gstin")
			self.dispatch_address = self.dispatch_address or dn.get("dispatch_address_name") or dn.get("company_address")
			self.ship_to_address = self.ship_to_address or dn.get("shipping_address_name") or dn.get("customer_address")
			self.place_of_supply = self.place_of_supply or dn.get("place_of_supply")
			self.transporter_id = self.transporter_id or dn.get("gst_transporter_id")
			self.mode_of_transport = self.mode_of_transport or dn.get("mode_of_transport") or "Road"
			self.vehicle_no = self.vehicle_no or dn.get("vehicle_no")
			self.vehicle_type = self.vehicle_type or dn.get("gst_vehicle_type") or "Regular"
			if not self.distance_km and dn.get("distance"):
				self.distance_km = cint(dn.get("distance"))
			if not self.hsn_summary:
				hsn_codes = sorted({i.gst_hsn_code for i in dn.items if getattr(i, "gst_hsn_code", None)})
				self.hsn_summary = ", ".join(hsn_codes)
		elif self.sales_invoice and frappe.db.exists("Sales Invoice", self.sales_invoice):
			si = frappe.get_doc("Sales Invoice", self.sales_invoice)
			self.company = self.company or si.company
			self.project = self.project or si.get("solar_project")
			self.party_type = "Customer"
			self.party = si.customer
			self.party_name = si.customer_name
			self.document_number = self.document_number or si.name
			self.document_date = self.document_date or si.posting_date
			if not self.transaction_value:
				self.transaction_value = flt(si.base_grand_total)
			self.supplier_gstin = self.supplier_gstin or si.get("company_gstin")
			self.recipient_gstin = self.recipient_gstin or si.get("billing_address_gstin")
			self.place_of_supply = self.place_of_supply or si.get("place_of_supply")

		if self.party and not self.party_name:
			field = "customer_name" if self.party_type == "Customer" else "supplier_name"
			self.party_name = frappe.db.get_value(self.party_type, self.party, field) or self.party

		if self.ship_to_address and (not self.state or not self.pincode):
			addr = frappe.db.get_value("Address", self.ship_to_address, ["state", "pincode"], as_dict=True)
			if addr:
				self.state = self.state or addr.state
				self.pincode = self.pincode or addr.pincode

	def _prevent_duplicate_active_ewb(self):
		if not self.delivery_note:
			return
		filters = {
			"delivery_note": self.delivery_note,
			"status": ["not in", ["Cancelled", "Failed"]],
		}
		if not self.is_new():
			filters["name"] = ["!=", self.name]
		existing = frappe.db.exists("Solar E-Way Bill", filters)
		if existing:
			frappe.throw(
				_("Active Solar E-Way Bill {0} already exists for Delivery Note {1}.").format(
					existing, self.delivery_note
				)
			)

	def validate_generation_readiness(self):
		"""Validate mandatory GST, address, value, and transport fields before generation."""
		missing = []
		if not self.document_number:
			missing.append(_("Document Number"))
		if flt(self.transaction_value) <= 0:
			missing.append(_("Transaction Value > 0"))
		if not self.place_of_supply and not self.state:
			missing.append(_("Place of Supply or State"))
		if not self.mode_of_transport:
			missing.append(_("Mode of Transport"))
		if self.mode_of_transport == "Road" and not (self.vehicle_no or self.transporter_doc_no):
			missing.append(_("Vehicle Number or LR / Transporter Doc No."))
		if cint(self.distance_km) <= 0:
			missing.append(_("Approximate Distance (km) > 0"))

		if missing:
			msg = _("Missing required E-Way Bill details: {0}").format(", ".join(missing))
			self.db_set("status", "Failed")
			self.db_set("error_message", msg)
			self.add_comment("Info", msg)
			frappe.throw(msg)


@frappe.whitelist()
def make_solar_eway_bill_from_delivery_note(delivery_note_name):
	"""Create or return an active Solar E-Way Bill linked to a Delivery Note."""
	require_suryasakti_access(EWB_ACTION_ROLES)
	dn = frappe.get_doc("Delivery Note", delivery_note_name)
	dn.check_permission("read")

	existing = frappe.db.get_value(
		"Solar E-Way Bill",
		{"delivery_note": dn.name, "status": ["not in", ["Cancelled", "Failed"]]},
		"name",
	)
	if existing:
		return {"solar_eway_bill": existing, "created": False}

	live_ready, _reason = has_live_india_compliance_credentials(dn.company)
	ewb = frappe.get_doc(
		{
			"doctype": "Solar E-Way Bill",
			"delivery_note": dn.name,
			"company": dn.company,
			"project": dn.get("solar_project"),
			"party_type": "Customer",
			"party": dn.customer,
			"demo_mode": 0 if live_ready else 1,
		}
	).insert()
	return {"solar_eway_bill": ewb.name, "created": True}


@frappe.whitelist()
def validate_ewaybill_record(ewb_name):
	"""Validate E-Way Bill fields and transition status to Ready for Generation."""
	require_suryasakti_access(EWB_ACTION_ROLES)
	doc = frappe.get_doc("Solar E-Way Bill", ewb_name)
	doc.check_permission("write")

	doc.validate_generation_readiness()
	doc.status = "Ready for Generation"
	doc.error_message = ""
	doc.save()
	doc.add_comment("Info", _("Validated and marked Ready for Generation."))
	return doc.as_dict()


@frappe.whitelist()
def generate_ewaybill_record(ewb_name, allow_demo_mode=0):
	"""Generate E-Way Bill via India Compliance when configured, or explicit Demo Mode simulation."""
	require_suryasakti_access(EWB_ACTION_ROLES)
	doc = frappe.get_doc("Solar E-Way Bill", ewb_name)
	doc.check_permission("write")

	if doc.status in ("Generated", "In Transit", "Delivered", "Extended"):
		frappe.throw(_("E-Way Bill {0} has already been generated ({1}).").format(doc.name, doc.e_waybill_number))

	doc.validate_generation_readiness()
	live_ready, reason = has_live_india_compliance_credentials(doc.company)

	if live_ready and not cint(allow_demo_mode):
		if not doc.delivery_note:
			frappe.throw(_("Live India Compliance E-Way Bill generation requires a linked Delivery Note."))
		from india_compliance.gst_india.utils.e_waybill import generate_e_waybill

		result = generate_e_waybill(doctype="Delivery Note", docname=doc.delivery_note)
		ewb_no = frappe.db.get_value("Delivery Note", doc.delivery_note, "ewaybill")
		log_name = frappe.db.get_value("e-Waybill Log", {"reference_doctype": "Delivery Note", "reference_name": doc.delivery_note, "is_cancelled": 0}, "name")
		doc.is_demo_simulated = 0
		doc.demo_mode = 0
		doc.e_waybill_number = ewb_no
		doc.e_waybill_log = log_name
		doc.generated_on = now_datetime()
		if log_name:
			doc.valid_upto = frappe.db.get_value("e-Waybill Log", log_name, "valid_upto")
		doc.status = "Generated"
		doc.api_response = json.dumps(result or {"status": "generated"}, indent=2, default=str)
		doc.error_message = ""
		doc.save()
		doc.add_comment("Info", _("Generated official E-Way Bill {0} via India Compliance.").format(ewb_no or ""))
		return doc.as_dict()

	if not cint(allow_demo_mode):
		frappe.throw(
			_("{0} Live generation is blocked. Enable Demo Mode explicitly to simulate a non-official E-Way Bill.").format(
				reason
			)
		)

	sim_number = f"DEMO-EWB-{doc.name}"
	generated_at = now_datetime()
	valid_until = add_days(generated_at, 1)
	doc.demo_mode = 1
	doc.is_demo_simulated = 1
	doc.e_waybill_number = sim_number
	doc.generated_on = generated_at
	doc.valid_upto = valid_until
	doc.status = "Generated"
	doc.error_message = ""
	doc.api_response = json.dumps(
		{
			"simulated": True,
			"official": False,
			"notice": "DEMO MODE SIMULATION ONLY - NOT SUBMITTED TO NIC GST PORTAL",
			"simulated_ewb_no": sim_number,
			"generated_on": str(generated_at),
			"valid_upto": str(valid_until),
			"reason_live_unavailable": reason,
		},
		indent=2,
	)
	doc.save()
	doc.add_comment("Info", _("Simulated non-official Demo E-Way Bill {0} (DEMO MODE).").format(sim_number))
	return doc.as_dict()


@frappe.whitelist()
def update_ewaybill_lifecycle(ewb_name, action, reason=None):
	"""Transition E-Way Bill lifecycle (in_transit, delivered, cancel, extend) with audit trail."""
	require_suryasakti_access(EWB_ACTION_ROLES)
	doc = frappe.get_doc("Solar E-Way Bill", ewb_name)
	doc.check_permission("write")

	if action == "in_transit":
		if doc.status not in ("Generated", "Extended"):
			frappe.throw(_("Only Generated or Extended E-Way Bills can be marked In Transit."))
		doc.status = "In Transit"
	elif action == "delivered":
		if doc.status not in ("Generated", "In Transit", "Extended"):
			frappe.throw(_("Only Generated, Extended, or In Transit E-Way Bills can be marked Delivered."))
		doc.status = "Delivered"
	elif action == "cancel":
		if doc.status not in ("Generated", "In Transit", "Extended"):
			frappe.throw(_("Only active Generated E-Way Bills can be cancelled."))
		if not reason:
			frappe.throw(_("Cancellation reason is required."))
		if not doc.is_demo_simulated:
			live_ready, err = has_live_india_compliance_credentials(doc.company)
			if not live_ready:
				frappe.throw(err)
			from india_compliance.gst_india.utils.e_waybill import cancel_e_waybill

			cancel_e_waybill(
				doctype="Delivery Note",
				docname=doc.delivery_note,
				values={"reason": reason, "remark": reason},
			)
		doc.status = "Cancelled"
		doc.cancelled_on = now_datetime()
		doc.cancellation_reason = reason
	elif action == "extend":
		if doc.status not in ("Generated", "In Transit", "Expired"):
			frappe.throw(_("Only active or expired E-Way Bills can be extended."))
		if not doc.is_demo_simulated:
			frappe.throw(_("Live E-Way Bill validity extension must be performed via India Compliance API."))
		doc.valid_upto = add_days(doc.valid_upto or now_datetime(), 1)
		doc.status = "Extended"
		doc.extension_details = f"DEMO EXTENDED on {now_datetime()}: {reason or 'Transit delay'}"
	else:
		frappe.throw(_("Unsupported action: {0}").format(action))

	doc.save()
	doc.add_comment("Info", _("E-Way Bill transition '{0}' applied. {1}").format(action, reason or ""))
	return doc.as_dict()
