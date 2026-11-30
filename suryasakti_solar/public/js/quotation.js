frappe.ui.form.on("Quotation", {
	refresh(frm) {
		frm.set_query("solar_site_survey", () => {
			const filters = { survey_status: "Approved" };
			if (frm.doc.quotation_to === "Customer" && frm.doc.party_name) {
				filters.customer = frm.doc.party_name;
			} else if (frm.doc.quotation_to === "Lead" && frm.doc.party_name) {
				filters.lead = frm.doc.party_name;
			}
			return { filters };
		});
	},
	solar_site_survey(frm) {
		if (!frm.doc.solar_site_survey) {
			return;
		}
		frappe.db.get_value(
			"Solar Site Survey",
			frm.doc.solar_site_survey,
			["recommended_capacity_kw", "project"]
		).then((r) => {
			if (!r.message) {
				return;
			}
			if (!frm.doc.system_capacity_kw && r.message.recommended_capacity_kw) {
				frm.set_value("system_capacity_kw", r.message.recommended_capacity_kw);
			}
			if (!frm.doc.solar_project && r.message.project) {
				frm.set_value("solar_project", r.message.project);
			}
		});
	},
});
