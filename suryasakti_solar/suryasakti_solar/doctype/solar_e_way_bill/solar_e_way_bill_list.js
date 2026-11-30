const EWB_STATUS_COLORS = {
	Draft: "gray",
	Validated: "blue",
	"Ready for Generation": "cyan",
	Generated: "green",
	"In Transit": "orange",
	Delivered: "green",
	Extended: "purple",
	Expired: "red",
	Cancelled: "red",
	Failed: "red",
};

frappe.listview_settings["Solar E-Way Bill"] = {
	add_fields: ["status", "is_demo_simulated", "e_waybill_number", "valid_upto"],
	get_indicator(doc) {
		const color = EWB_STATUS_COLORS[doc.status] || "gray";
		const label = doc.is_demo_simulated ? `${__(doc.status)} (DEMO)` : __(doc.status);
		return [label, color, `status,=,${doc.status}`];
	},
};
