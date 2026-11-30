frappe.ui.form.on("Solar Service Visit", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.stock_entry) {
			return;
		}
		frm.add_custom_button(__("Issue Replacement Part"), () => {
			frappe.prompt(
				[
					{ fieldname: "item_code", label: __("Part Item"), fieldtype: "Link", options: "Item", reqd: 1 },
					{ fieldname: "qty", label: __("Quantity"), fieldtype: "Float", default: 1, reqd: 1 },
					{ fieldname: "warehouse", label: __("Source Warehouse"), fieldtype: "Link", options: "Warehouse", reqd: 1 },
				],
				(values) => {
					frappe.call({
						method: "suryasakti_solar.suryasakti_solar.doctype.solar_service_visit.solar_service_visit.create_parts_stock_entry",
						args: {
							visit_name: frm.doc.name,
							item_code: values.item_code,
							qty: values.qty,
							warehouse: values.warehouse,
						},
						freeze: true,
						callback: () => frm.reload_doc(),
					});
				},
				__("Issue Replacement Part"),
				__("Submit Stock Issue")
			);
		}, __("Actions"));
	},
});
