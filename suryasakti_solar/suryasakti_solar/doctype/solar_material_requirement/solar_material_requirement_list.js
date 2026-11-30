const MRP_STATUS_COLORS = {
	Draft: "gray",
	"Materials Ready": "green",
	"Procurement In Progress": "blue",
	"Shortage Pending": "orange",
	Issued: "purple",
};

frappe.listview_settings["Solar Material Requirement"] = {
	add_fields: ["status", "project", "required_by_date"],
	get_indicator(doc) {
		const color = MRP_STATUS_COLORS[doc.status] || "gray";
		return [__(doc.status), color, `status,=,${doc.status}`];
	},
};
