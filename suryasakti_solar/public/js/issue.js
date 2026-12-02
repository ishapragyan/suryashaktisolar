frappe.ui.form.on("Issue", {
	refresh(frm) {
		if (frm.is_new()) {
			return;
		}
		frm.add_custom_button(__("Solar Service Visit"), () => {
			frappe.new_doc("Solar Service Visit", {
				issue: frm.doc.name,
				customer: frm.doc.customer || undefined,
				project: frm.doc.solar_project || undefined,
				installation: frm.doc.solar_installation || undefined,
				technician: frm.doc.assigned_technician || undefined,
				visit_date: frm.doc.scheduled_visit || frappe.datetime.get_today(),
			});
		}, __("Create"));

		frm.add_custom_button(__("Service Visits"), () => {
			frappe.set_route("List", "Solar Service Visit", { issue: frm.doc.name });
		}, __("View"));
	},
});
