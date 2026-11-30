# Copyright (c) 2026, Suryasakti Solar and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class SolarSiteSurvey(Document):
	"""Site survey and solar feasibility assessment linked to Lead/Customer and Project."""

	def validate(self):
		"""Validate parent linkage, numeric measurements, and sync prospect display fields."""
		if not self.lead and not self.customer:
			frappe.throw(_("Please link at least a Lead or a Customer to this Site Survey."))

		for fieldname, label in (
			("available_roof_area", "Available Roof Area (Sq. Ft.)"),
			("recommended_capacity_kw", "Recommended Capacity (kW)"),
		):
			value = self.get(fieldname)
			if value is not None and flt(value) < 0:
				frappe.throw(_("{0} cannot be negative.").format(_(label)))

		self._sync_customer_and_lead_context()

	def _sync_customer_and_lead_context(self):
		"""Reuse existing Customer linked to Lead without duplicating master records."""
		if self.lead and not self.customer:
			existing_customer = frappe.db.get_value("Customer", {"lead_name": self.lead}, "name")
			if existing_customer:
				self.customer = existing_customer

		if self.customer:
			self.customer_name = frappe.db.get_value("Customer", self.customer, "customer_name") or self.customer
		elif self.lead:
			lead_data = frappe.db.get_value(
				"Lead",
				self.lead,
				["lead_name", "company_name", "site_location", "estimated_capacity_kw", "solar_requirement"],
				as_dict=True,
			)
			if lead_data:
				self.customer_name = lead_data.company_name or lead_data.lead_name or self.lead
				if not self.site_location and lead_data.site_location:
					self.site_location = lead_data.site_location
				if not self.recommended_capacity_kw and lead_data.estimated_capacity_kw:
					self.recommended_capacity_kw = lead_data.estimated_capacity_kw
				if not self.recommended_system_type and lead_data.solar_requirement in ("On-Grid", "Off-Grid", "Hybrid"):
					self.recommended_system_type = lead_data.solar_requirement

	def on_update(self):
		"""Sync Lead solar_stage when a Site Survey is scheduled or approved."""
		if not self.lead or not frappe.db.has_column("Lead", "solar_stage"):
			return

		current_stage = frappe.db.get_value("Lead", self.lead, "solar_stage")
		if self.survey_status == "Approved" and current_stage in (
			None,
			"",
			"New",
			"Contacted",
			"Qualified",
			"Site Survey Required",
		):
			frappe.db.set_value("Lead", self.lead, "solar_stage", "Survey Completed")
		elif self.survey_status in ("Scheduled", "In Progress") and current_stage in (None, "", "New", "Contacted", "Qualified"):
			frappe.db.set_value("Lead", self.lead, "solar_stage", "Site Survey Required")


@frappe.whitelist()
def make_quotation_from_survey(survey_name):
	"""Build a Quotation pre-filled from an Approved Solar Site Survey."""
	survey = frappe.get_doc("Solar Site Survey", survey_name)
	survey.check_permission("read")
	frappe.has_permission("Quotation", "create", throw=True)

	if survey.survey_status != "Approved":
		frappe.throw(_("Only Approved Site Surveys can be converted into a Quotation."))

	quotation = frappe.new_doc("Quotation")
	if survey.customer:
		quotation.quotation_to = "Customer"
		quotation.party_name = survey.customer
	else:
		quotation.quotation_to = "Lead"
		quotation.party_name = survey.lead

	quotation.solar_site_survey = survey.name
	quotation.system_capacity_kw = survey.recommended_capacity_kw
	if survey.project:
		quotation.solar_project = survey.project
	if survey.site_address:
		quotation.customer_address = survey.site_address

	return quotation.as_dict()
