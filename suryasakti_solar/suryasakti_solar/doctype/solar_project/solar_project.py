import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate


class SolarProject(Document):
	"""App-owned master DocType for Suryasakti Solar projects, isolated from standard ERPNext Project."""

	def validate(self):
		self._ensure_company()
		self._validate_metrics_and_dates()
		self._sync_status_from_stage()

	def _ensure_company(self):
		if self.company:
			return
		self.company = (
			frappe.defaults.get_user_default("Company")
			or frappe.db.get_single_value("Global Defaults", "default_company")
		)

	def _validate_metrics_and_dates(self):
		if flt(self.system_capacity_kw) < 0:
			frappe.throw(_("System Capacity (kW) cannot be negative."))
		if flt(self.estimated_costing) < 0:
			frappe.throw(_("Estimated Costing cannot be negative."))
		if flt(self.percent_complete) < 0 or flt(self.percent_complete) > 100:
			frappe.throw(_("Completion Percentage must be between 0 and 100."))
		if self.expected_start_date and self.expected_end_date:
			if getdate(self.expected_end_date) < getdate(self.expected_start_date):
				frappe.throw(_("Expected Completion Date cannot be earlier than Start Date."))

	def _sync_status_from_stage(self):
		if self.solar_project_stage == "Completed":
			self.status = "Completed"
			if flt(self.percent_complete) <= 0:
				self.percent_complete = 100.0
		elif self.solar_project_stage == "Cancelled":
			self.status = "Cancelled"
		elif self.solar_project_stage == "On Hold":
			self.status = "On Hold"
		elif self.status in ("Completed", "Cancelled", "On Hold"):
			# Reopened stage keeps status explicit if user cleared terminal stage
			self.status = "Open"
