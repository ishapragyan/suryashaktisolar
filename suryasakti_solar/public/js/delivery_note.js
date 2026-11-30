frappe.ui.form.on("Delivery Note", {
	refresh(frm) {
		if (frm.is_new()) {
			return;
		}

		frm.add_custom_button(__("Solar E-Way Bill"), () => {
			frappe.call({
				method: "suryasakti_solar.suryasakti_solar.doctype.solar_e_way_bill.solar_e_way_bill.make_solar_eway_bill_from_delivery_note",
				args: { delivery_note_name: frm.doc.name },
				freeze: true,
				callback(r) {
					if (r.message && r.message.solar_eway_bill) {
						frappe.set_route("Form", "Solar E-Way Bill", r.message.solar_eway_bill);
					}
				},
			});
		}, __("Create"));

		frm.add_custom_button(__("Solar E-Way Bills"), () => {
			frappe.set_route("List", "Solar E-Way Bill", { delivery_note: frm.doc.name });
		}, __("View"));
	},
});
