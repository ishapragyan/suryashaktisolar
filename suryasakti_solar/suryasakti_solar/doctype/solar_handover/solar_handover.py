import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, cint, nowdate


class SolarHandover(Document):
	"""Customer handover and warranty activation record."""

	def validate(self):
		"""Compute warranty end date and validate completion prerequisites."""
		if not self.project or not frappe.db.exists("Solar Project", self.project):
			frappe.throw(_("A valid Solar Project is required."))

		if not self.customer:
			self.customer = frappe.db.get_value("Solar Project", self.project, "customer")

		if cint(self.warranty_months) < 0:
			frappe.throw(_("Warranty (Months) cannot be negative."))

		if self.warranty_start_date and cint(self.warranty_months) > 0:
			self.warranty_end_date = add_months(self.warranty_start_date, cint(self.warranty_months))

		if self.status == "Completed" and self.installation:
			from suryasakti_solar.suryasakti_solar.doctype.solar_installation.solar_installation import (
				ensure_installation_passed_qc,
			)

			ensure_installation_passed_qc(self.installation)

	def on_update(self):
		"""Mark Installation and Project Completed when Handover is Completed."""
		if self.status != "Completed":
			return
		if self.installation:
			frappe.db.set_value(
				"Solar Installation",
				self.installation,
				{
					"stage": "Customer handover",
					"actual_completion": self.handover_date or nowdate(),
				},
			)
		if self.project and frappe.db.exists("Solar Project", self.project):
			frappe.db.set_value(
				"Solar Project",
				self.project,
				{
					"solar_project_stage": "Completed",
					"status": "Completed",
					"actual_end_date": self.handover_date or nowdate(),
					"percent_complete": 100.0,
				},
			)
