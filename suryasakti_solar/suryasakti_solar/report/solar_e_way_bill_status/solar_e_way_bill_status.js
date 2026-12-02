frappe.query_reports["Solar E-Way Bill Status"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company", default: frappe.defaults.get_user_default("Company") },
		{ fieldname: "project", label: __("Solar Project"), fieldtype: "Link", options: "Solar Project" },
		{
			fieldname: "status",
			label: __("Status"),
			fieldtype: "Select",
			options: "\nDraft\nValidated\nReady for Generation\nGenerated\nIn Transit\nDelivered\nFailed\nCancelled\nExpired\nExtended",
		},
		{ fieldname: "demo_only", label: __("Demo Simulated Only"), fieldtype: "Check" },
	],
};
