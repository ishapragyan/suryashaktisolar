frappe.query_reports["Solar Lead Pipeline"] = {
	filters: [
		{ fieldname: "from_date", label: __("From Date"), fieldtype: "Date" },
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date" },
		{
			fieldname: "solar_stage",
			label: __("Solar Stage"),
			fieldtype: "Select",
			options: "\nNew\nContacted\nQualified\nSite Survey Required\nSurvey Completed\nQuotation Sent\nNegotiation\nConverted\nLost",
		},
		{
			fieldname: "customer_category",
			label: __("Customer Category"),
			fieldtype: "Select",
			options: "\nResidential\nCommercial\nIndustrial\nInstitutional\nAgricultural",
		},
	],
};
