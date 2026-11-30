import frappe
from frappe import _
from frappe.model.document import Document

MANDATORY_QC_FIELDS = (
	("electrical_safety_ok", "Electrical Safety Checklist Passed"),
	("wiring_inspection_ok", "Wiring Inspection Passed"),
	("panel_alignment_ok", "Panel Alignment Passed"),
	("mounting_inspection_ok", "Mounting Inspection Passed"),
	("inverter_config_ok", "Inverter Configuration Verified"),
	("earthing_verified_ok", "Earthing Verification Passed"),
	("performance_testing_ok", "Performance Testing Passed"),
)


class InstallationInspection(Document):
	"""Quality & safety inspection gating Solar Commissioning."""

	def validate(self):
		"""Sync project from installation and require all 7 checks before marking Passed."""
		if not self.installation or not frappe.db.exists("Solar Installation", self.installation):
			frappe.throw(_("A valid Solar Installation is required."))

		self.project = frappe.db.get_value("Solar Installation", self.installation, "project")

		if self.inspection_result == "Passed":
			incomplete = [_(label) for field, label in MANDATORY_QC_FIELDS if not self.get(field)]
			if incomplete:
				frappe.throw(
					_("Cannot mark Inspection as Passed until all mandatory checks are completed: {0}").format(
						", ".join(incomplete)
					)
				)

	def on_update(self):
		"""Advance linked Solar Installation to Quality inspection when Passed."""
		if self.inspection_result == "Passed" and self.installation:
			current = frappe.db.get_value("Solar Installation", self.installation, "stage")
			if current not in ("Commissioning", "Customer handover"):
				frappe.db.set_value("Solar Installation", self.installation, "stage", "Quality inspection")
				if self.project and frappe.db.has_column("Project", "solar_project_stage"):
					frappe.db.set_value("Project", self.project, "solar_project_stage", "Quality Inspection")
