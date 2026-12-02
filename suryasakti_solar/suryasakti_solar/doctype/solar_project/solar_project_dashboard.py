from frappe import _


def get_data():
	"""Connections displayed inside the Solar Project form dashboard."""
	return {
		"fieldname": "project",
		"non_standard_fieldnames": {
			"Quotation": "solar_project",
			"Sales Order": "solar_project",
			"Purchase Order": "solar_project",
			"Purchase Receipt": "solar_project",
			"Material Request": "solar_project",
			"Stock Entry": "solar_project",
			"Delivery Note": "solar_project",
			"Sales Invoice": "solar_project",
			"Purchase Invoice": "solar_project",
			"Payment Entry": "solar_project",
			"Task": "solar_project",
			"Issue": "solar_project",
		},
		"transactions": [
			{
				"label": _("Sales & Engineering"),
				"items": [
					"Quotation",
					"Sales Order",
					"Solar Site Survey",
					"Solar Material Requirement",
				],
			},
			{
				"label": _("Procurement & Logistics"),
				"items": [
					"Material Request",
					"Purchase Order",
					"Purchase Receipt",
					"Stock Entry",
					"Delivery Note",
					"Solar E-Way Bill",
				],
			},
			{
				"label": _("Installation & Commissioning"),
				"items": [
					"Solar Installation",
					"Installation Inspection",
					"Solar Commissioning",
					"Solar Handover",
				],
			},
			{
				"label": _("Billing & Service"),
				"items": [
					"Sales Invoice",
					"Purchase Invoice",
					"Payment Entry",
					"Issue",
					"Solar Service Visit",
				],
			},
		],
	}
