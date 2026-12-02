frappe.ui.form.on("Solar Commissioning", {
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
		if (frm.doc.status === "Completed" && frm.doc.installation) {
			frm.add_custom_button(__("Customer Handover"), () => {
				frappe.call({
					method: "suryasakti_solar.suryasakti_solar.doctype.solar_installation.solar_installation.make_handover",
					args: { installation_name: frm.doc.installation },
					callback(r) {
						if (r.message && r.message.handover) {
							frappe.set_route("Form", "Solar Handover", r.message.handover);
						}
					},
				});
			}, __("Create"));
		}
	},
});
