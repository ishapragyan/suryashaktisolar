frappe.query_reports["Solar Service and Warranty History"] = {
	filters: [
		{ fieldname: "project", label: __("Solar Project"), fieldtype: "Link", options: "Solar Project" },
		{ fieldname: "customer", label: __("Customer"), fieldtype: "Link", options: "Customer" },
		{
			fieldname: "warranty_status",
			label: __("Warranty Status"),
			fieldtype: "Select",
			options: "\nIn Warranty\nOut of Warranty\nAMC Active",
		},
		{
			fieldname: "complaint_category",
			label: __("Category"),
			fieldtype: "Select",
			options: "\nPanel issue\nInverter issue\nBattery issue\nElectrical fault\nWiring issue\nPerformance problem\nMaintenance\nPhysical damage\nGeneral enquiry",
		},
		{
			fieldname: "service_stage",
			label: __("Service Stage"),
			fieldtype: "Select",
			options: "\nNew\nAssigned\nScheduled\nIn Progress\nWaiting for Parts\nResolved\nClosed",
		},
	],
};
