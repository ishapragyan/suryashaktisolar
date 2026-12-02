frappe.ui.form.on("Installation Inspection", {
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
		if (frm.doc.inspection_result === "Passed" && frm.doc.installation) {
			frm.add_custom_button(__("Commissioning"), () => {
				frappe.call({
					method: "suryasakti_solar.suryasakti_solar.doctype.solar_installation.solar_installation.make_commissioning",
					args: { installation_name: frm.doc.installation },
					callback(r) {
						if (r.message && r.message.commissioning) {
							frappe.set_route("Form", "Solar Commissioning", r.message.commissioning);
						}
					},
				});
			}, __("Create"));
		}
	},
});
