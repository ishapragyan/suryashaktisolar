import frappe
from frappe import _
from frappe.model.document import Document

from suryasakti_solar.suryasakti_solar.doctype.solar_installation.solar_installation import (
	ensure_installation_passed_qc,
)


class SolarCommissioning(Document):
	"""Commissioning record gated by a Passed Installation Inspection."""

	def validate(self):
		"""Sync Project/Customer and block Completed status until mandatory QC is Passed."""
		if not self.installation or not frappe.db.exists("Solar Installation", self.installation):
			frappe.throw(_("A valid Solar Installation is required."))

		inst_data = frappe.db.get_value(
			"Solar Installation", self.installation, ["project", "customer"], as_dict=True
		)
		self.project = inst_data.project
		self.customer = inst_data.customer

		if self.status == "Completed":
			ensure_installation_passed_qc(self.installation)

	def on_update(self):
		"""Advance Installation and Project stage when Commissioning is Completed."""
		if self.status == "Completed":
			frappe.db.set_value("Solar Installation", self.installation, "stage", "Commissioning")
			if self.project and frappe.db.has_column("Project", "solar_project_stage"):
				frappe.db.set_value("Project", self.project, "solar_project_stage", "Commissioning")
