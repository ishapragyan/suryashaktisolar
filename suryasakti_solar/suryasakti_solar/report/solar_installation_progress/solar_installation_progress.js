frappe.query_reports["Solar Installation Progress"] = {
	filters: [
		{ fieldname: "project", label: __("Solar Project"), fieldtype: "Link", options: "Solar Project" },
		{ fieldname: "team_leader", label: __("Team Leader"), fieldtype: "Link", options: "Employee" },
		{
			fieldname: "stage",
			label: __("Installation Stage"),
			fieldtype: "Select",
			options: "\nSite readiness verification\nMaterial readiness\nMaterial dispatch\nMaterial received at site\nMounting structure installation\nSolar panel installation\nInverter installation\nElectrical wiring\nEarthing and safety checks\nSystem testing\nQuality inspection\nCommissioning\nCustomer handover",
		},
	],
};
