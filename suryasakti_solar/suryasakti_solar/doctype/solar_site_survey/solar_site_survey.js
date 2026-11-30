// Copyright (c) 2026, Suryasakti Solar and contributors
// For license information, please see license.txt

frappe.ui.form.on("Solar Site Survey", {
	refresh(frm) {
		if (frm.is_new()) {
			return;
		}

		if (frm.doc.survey_status === "Approved") {
			frm.add_custom_button(__("Create Quotation"), () => {
				frappe.call({
					method: "suryasakti_solar.suryasakti_solar.doctype.solar_site_survey.solar_site_survey.make_quotation_from_survey",
					args: { survey_name: frm.doc.name },
					callback(r) {
						if (r.message) {
							const doc = frappe.model.sync(r.message)[0];
							frappe.set_route("Form", doc.doctype, doc.name);
						}
					},
				});
			}, __("Create"));
		}

		if (frm.doc.lead) {
			frm.add_custom_button(__("Lead"), () => frappe.set_route("Form", "Lead", frm.doc.lead), __("View"));
		}
		if (frm.doc.customer) {
			frm.add_custom_button(__("Customer"), () => frappe.set_route("Form", "Customer", frm.doc.customer), __("View"));
		}
		if (frm.doc.project) {
			frm.add_custom_button(__("Project Hub"), () => {
				frappe.route_options = { project: frm.doc.project };
				frappe.set_route("solar-project-hub");
			}, __("View"));
		}
	},
});
