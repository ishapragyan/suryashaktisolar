frappe.ui.form.on("Solar Installation", {
	refresh(frm) {
		if (frm.is_new()) {
			return;
		}
		frm.add_custom_button(__("Quality Inspection"), () => {
			frappe.call({
				method: "suryasakti_solar.suryasakti_solar.doctype.solar_installation.solar_installation.make_quality_inspection",
				args: { installation_name: frm.doc.name },
				callback(r) {
					if (r.message && r.message.inspection) {
						frappe.set_route("Form", "Installation Inspection", r.message.inspection);
					}
				},
			});
		}, __("Create"));

		frm.add_custom_button(__("Commissioning"), () => {
			frappe.call({
				method: "suryasakti_solar.suryasakti_solar.doctype.solar_installation.solar_installation.make_commissioning",
				args: { installation_name: frm.doc.name },
				callback(r) {
					if (r.message && r.message.commissioning) {
						frappe.set_route("Form", "Solar Commissioning", r.message.commissioning);
					}
				},
			});
		}, __("Create"));

		frm.add_custom_button(__("Customer Handover"), () => {
			frappe.call({
				method: "suryasakti_solar.suryasakti_solar.doctype.solar_installation.solar_installation.make_handover",
				args: { installation_name: frm.doc.name },
				callback(r) {
					if (r.message && r.message.handover) {
						frappe.set_route("Form", "Solar Handover", r.message.handover);
					}
				},
			});
		}, __("Create"));
	},
});
