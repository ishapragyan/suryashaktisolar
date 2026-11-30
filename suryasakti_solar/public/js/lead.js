frappe.ui.form.on("Lead", {
	refresh(frm) {
		if (frm.is_new()) {
			return;
		}

		frm.add_custom_button(__("Solar Site Survey"), () => {
			frappe.new_doc("Solar Site Survey", {
				lead: frm.doc.name,
				customer: frm.doc.customer || undefined,
				site_location: frm.doc.site_location || frm.doc.city || "",
				recommended_capacity_kw: frm.doc.estimated_capacity_kw || 0,
			});
		}, __("Create"));

		frm.add_custom_button(__("Site Surveys"), () => {
			frappe.set_route("List", "Solar Site Survey", { lead: frm.doc.name });
		}, __("View"));
	},
});
