frappe.query_reports["Solar Material Usage and Shortages"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", default: frappe.defaults.get_user_default("Company") },
		{ fieldname: "project", label: __("Solar Project"), fieldtype: "Link", options: "Solar Project" },
		{
			fieldname: "status",
			label: __("Plan Status"),
			fieldtype: "Select",
			options: "\nDraft\nMaterials Ready\nProcurement In Progress\nShortage Pending\nIssued",
		},
	],
};
