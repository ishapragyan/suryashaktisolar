frappe.ui.form.on("Solar Project", {
	refresh(frm) {
		if (!frm.is_new()) {
			frm.add_custom_button(__("Solar Project Hub"), () => {
				frappe.set_route("solar-project-hub", { project: frm.doc.name });
			}, __("View"));

			frm.add_custom_button(__("Create Material Requirement"), () => {
				frappe.new_doc("Solar Material Requirement", {
					project: frm.doc.name,
					customer: frm.doc.customer,
					sales_order: frm.doc.sales_order,
					solar_site_survey: frm.doc.solar_site_survey,
				});
			}, __("Create"));

			frm.add_custom_button(__("Create Installation"), () => {
				frappe.new_doc("Solar Installation", {
					project: frm.doc.name,
					customer: frm.doc.customer,
					sales_order: frm.doc.sales_order,
					solar_site_survey: frm.doc.solar_site_survey,
					project_manager: frm.doc.project_manager,
				});
			}, __("Create"));
		}

		if (frm.doc.solar_project_stage) {
			const stage_colors = {
				"Planning": "grey",
				"Approved": "blue",
				"Material Planning": "blue",
				"Procurement": "orange",
				"Ready for Installation": "cyan",
				"Installation In Progress": "yellow",
				"Quality Inspection": "purple",
				"Commissioning": "indigo",
				"Completed": "green",
				"On Hold": "red",
				"Cancelled": "darkgrey",
			};
			frm.dashboard.set_headline(
				`<span class="indicator-pill ${stage_colors[frm.doc.solar_project_stage] || "blue"}">${__(frm.doc.solar_project_stage)}</span>`
				+ (frm.doc.system_capacity_kw ? ` &nbsp;<strong>${flt(frm.doc.system_capacity_kw)} kW</strong>` : "")
			);
		}
	},
});
