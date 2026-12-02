frappe.ui.form.on("Solar Handover", {
	refresh(frm) {
		if (frm.is_new()) {
			return;
		}
		if (frm.doc.installation) {
			frm.add_custom_button(__("Solar Installation"), () => {
				frappe.set_route("Form", "Solar Installation", frm.doc.installation);
			}, __("View"));
		}
		if (frm.doc.project) {
			frm.add_custom_button(__("Solar Project Hub"), () => {
				frappe.route_options = { project: frm.doc.project };
				frappe.set_route("solar-project-hub");
			}, __("View"));
		}
	},
});
