frappe.query_reports["Solar Project Profitability"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", default: frappe.defaults.get_user_default("Company") },
		{ fieldname: "project", label: __("Solar Project"), fieldtype: "Link", options: "Solar Project" },
		{ fieldname: "status", label: __("Project Status"), fieldtype: "Select", options: "\nOpen\nCompleted\nCancelled\nOn Hold" },
		{
			fieldname: "solar_project_stage",
			label: __("Solar Stage"),
			fieldtype: "Select",
			options: "\nPlanning\nApproved\nMaterial Planning\nProcurement\nReady for Installation\nInstallation In Progress\nQuality Inspection\nCommissioning\nCompleted\nOn Hold\nCancelled",
		},
	],
};
