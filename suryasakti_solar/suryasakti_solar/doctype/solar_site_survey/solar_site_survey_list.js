const SURVEY_STATUS_COLORS = {
	Scheduled: "blue",
	"In Progress": "orange",
	Completed: "purple",
	Approved: "green",
	Rejected: "red",
};

frappe.listview_settings["Solar Site Survey"] = {
	add_fields: ["survey_status", "customer_name", "recommended_capacity_kw", "survey_date"],
	get_indicator(doc) {
		const color = SURVEY_STATUS_COLORS[doc.survey_status] || "gray";
		return [__(doc.survey_status), color, `survey_status,=,${doc.survey_status}`];
	},
};
