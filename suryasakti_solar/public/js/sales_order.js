frappe.ui.form.on("Sales Order", {
	refresh(frm) {
		if (frm.doc.docstatus !== 1) {
			return;
		}

		if (!frm.doc.solar_project) {
			frm.add_custom_button(__("Create Solar Project"), () => {
				frappe.call({
					method: "suryasakti_solar.custom.sales.create_or_link_solar_project",
					args: { sales_order_name: frm.doc.name },
					freeze: true,
					callback(r) {
						if (r.message && r.message.project) {
							frm.reload_doc();
							frappe.show_alert({
								message: __("Solar Project {0} linked.", [r.message.project]),
								indicator: "green",
							});
						}
					},
				});
			}, __("Create"));
		} else {
			frm.add_custom_button(__("Solar Project Hub"), () => {
				frappe.route_options = { project: frm.doc.solar_project };
				frappe.set_route("solar-project-hub");
			}, __("View"));
		}
	},
});
