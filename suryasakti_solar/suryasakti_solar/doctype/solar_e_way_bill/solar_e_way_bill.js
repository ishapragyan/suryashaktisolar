frappe.ui.form.on("Solar E-Way Bill", {
	refresh(frm) {
		if (frm.doc.is_demo_simulated) {
			frm.dashboard.set_headline_alert(
				__("DEMO MODE: This E-Way Bill number is simulated and NOT an official government NIC E-Way Bill."),
				"orange"
			);
		} else if (!frm.doc.e_waybill_number) {
			frm.dashboard.set_headline_alert(
				__("Live NIC/GSP generation requires configured GST Settings credentials; Demo Mode simulation is available for demonstrations."),
				"blue"
			);
		}

		if (frm.is_new()) {
			return;
		}

		if (["Draft", "Failed"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Validate Details"), () => {
				frappe.call({
					method: "suryasakti_solar.suryasakti_solar.doctype.solar_e_way_bill.solar_e_way_bill.validate_ewaybill_record",
					args: { ewb_name: frm.doc.name },
					freeze: true,
					callback: () => frm.reload_doc(),
				});
			});
		}

		if (["Draft", "Validated", "Ready for Generation", "Failed"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Generate / Simulate E-Way Bill"), () => {
				const allowDemo = cint(frm.doc.demo_mode) ? 1 : 0;
				frappe.call({
					method: "suryasakti_solar.suryasakti_solar.doctype.solar_e_way_bill.solar_e_way_bill.generate_ewaybill_record",
					args: { ewb_name: frm.doc.name, allow_demo_mode: allowDemo },
					freeze: true,
					callback: () => frm.reload_doc(),
				});
			}, __("Actions"));
		}

		if (["Generated", "Extended"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Mark In Transit"), () => {
				frappe.call({
					method: "suryasakti_solar.suryasakti_solar.doctype.solar_e_way_bill.solar_e_way_bill.update_ewaybill_lifecycle",
					args: { ewb_name: frm.doc.name, action: "in_transit" },
					callback: () => frm.reload_doc(),
				});
			}, __("Actions"));
		}

		if (["Generated", "In Transit", "Extended"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Mark Delivered"), () => {
				frappe.call({
					method: "suryasakti_solar.suryasakti_solar.doctype.solar_e_way_bill.solar_e_way_bill.update_ewaybill_lifecycle",
					args: { ewb_name: frm.doc.name, action: "delivered" },
					callback: () => frm.reload_doc(),
				});
			}, __("Actions"));

			frm.add_custom_button(__("Cancel E-Way Bill"), () => {
				frappe.prompt(
					{ fieldname: "reason", label: __("Cancellation Reason"), fieldtype: "Small Text", reqd: 1 },
					(values) => {
						frappe.call({
							method: "suryasakti_solar.suryasakti_solar.doctype.solar_e_way_bill.solar_e_way_bill.update_ewaybill_lifecycle",
							args: { ewb_name: frm.doc.name, action: "cancel", reason: values.reason },
							callback: () => frm.reload_doc(),
						});
					},
					__("Cancel E-Way Bill"),
					__("Confirm Cancel")
				);
			}, __("Actions"));
		}
	},
});
