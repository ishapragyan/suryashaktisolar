frappe.ui.form.on("Project", {
	refresh(frm) {
		if (frm.is_new()) {
			return;
		}
		frm.add_custom_button(__("Solar Project Hub"), () => {
			frappe.route_options = { project: frm.doc.name };
			frappe.set_route("solar-project-hub");
		}, __("View"));
	},
});
