import frappe
from frappe import _
from frappe.model.document import Document

DEFAULT_INSTALLATION_CHECKLIST = (
	"Site readiness and shadow check verified",
	"All solar materials received and verified at site",
	"Mounting structure anchored and aligned",
	"Solar PV panels mounted and torqued",
	"Inverter mounted in ventilated shade location",
	"DC and AC cabling routed with conduits",
	"Earthing pits and lightning arrestor installed",
	"ACDB / DCDB protection devices connected",
	"Polarity, VOC, and insulation resistance tested",
	"Supervisor safety & handover walkthrough complete",
)

GATED_POST_QC_STAGES = frozenset({"Commissioning", "Customer handover"})


class SolarInstallation(Document):
	"""Tracks physical solar installation stages, team, and checklist completion."""

	def validate(self):
		"""Seed default checklist if empty, compute completion %, enforce QC gate, and sync Solar Project."""
		if not self.project or not frappe.db.exists("Solar Project", self.project):
			frappe.throw(_("A valid Solar Project is required."))

		if not self.customer:
			self.customer = frappe.db.get_value("Solar Project", self.project, "customer")

		if self.is_new() and not (self.checklist or []):
			for title in DEFAULT_INSTALLATION_CHECKLIST:
				self.append("checklist", {"task_title": title, "is_mandatory": 1, "status": "Pending"})

		self._compute_completion_percentage()

		if self.stage in GATED_POST_QC_STAGES:
			ensure_installation_passed_qc(self.name)

	def _compute_completion_percentage(self):
		rows = self.checklist or []
		if not rows:
			self.completion_percentage = 0.0
			return
		completed = sum(1 for r in rows if r.status == "Completed")
		self.completion_percentage = round((completed / len(rows)) * 100.0, 2)

	def on_update(self):
		"""Reflect installation stage onto Solar Project cleanly."""
		if not self.project or not frappe.db.exists("Solar Project", self.project):
			return
		stage_map = {
			"Quality inspection": "Quality Inspection",
			"Commissioning": "Commissioning",
			"Customer handover": "Completed",
		}
		target = stage_map.get(self.stage, "Installation In Progress")
		frappe.db.set_value("Solar Project", self.project, "solar_project_stage", target)


def ensure_installation_passed_qc(installation_name):
	"""Verify at least one Passed Installation Inspection with all 7 mandatory checks exists."""
	if not installation_name or not frappe.db.exists("Solar Installation", installation_name):
		frappe.throw(_("A valid Solar Installation is required."))

	passed = frappe.get_all(
		"Installation Inspection",
		filters={
			"installation": installation_name,
			"inspection_result": "Passed",
			"electrical_safety_ok": 1,
			"wiring_inspection_ok": 1,
			"panel_alignment_ok": 1,
			"mounting_inspection_ok": 1,
			"inverter_config_ok": 1,
			"earthing_verified_ok": 1,
			"performance_testing_ok": 1,
		},
		pluck="name",
		limit=1,
	)
	if not passed:
		frappe.throw(
			_("Commissioning and Handover require a Passed Installation Inspection with all 7 mandatory checks verified for {0}.").format(
				installation_name
			)
		)


@frappe.whitelist()
def make_quality_inspection(installation_name):
	"""Create an Installation Inspection linked to this Solar Installation."""
	inst = frappe.get_doc("Solar Installation", installation_name)
	inst.check_permission("read")
	frappe.has_permission("Installation Inspection", "create", throw=True)
	qc = frappe.get_doc(
		{
			"doctype": "Installation Inspection",
			"installation": inst.name,
			"project": inst.project,
		}
	).insert()
	return {"inspection": qc.name}


@frappe.whitelist()
def make_commissioning(installation_name):
	"""Create a draft Solar Commissioning linked to this Solar Installation."""
	inst = frappe.get_doc("Solar Installation", installation_name)
	inst.check_permission("read")
	frappe.has_permission("Solar Commissioning", "create", throw=True)
	com = frappe.get_doc(
		{
			"doctype": "Solar Commissioning",
			"installation": inst.name,
			"project": inst.project,
			"customer": inst.customer,
		}
	).insert()
	return {"commissioning": com.name}


@frappe.whitelist()
def make_handover(installation_name):
	"""Create a Solar Handover linked to this Solar Installation and Commissioning."""
	inst = frappe.get_doc("Solar Installation", installation_name)
	inst.check_permission("read")
	frappe.has_permission("Solar Handover", "create", throw=True)
	commissioning = frappe.db.get_value(
		"Solar Commissioning", {"installation": inst.name, "status": "Completed"}, "name"
	)
	handover = frappe.get_doc(
		{
			"doctype": "Solar Handover",
			"project": inst.project,
			"installation": inst.name,
			"commissioning": commissioning,
			"customer": inst.customer,
		}
	).insert()
	return {"handover": handover.name}
