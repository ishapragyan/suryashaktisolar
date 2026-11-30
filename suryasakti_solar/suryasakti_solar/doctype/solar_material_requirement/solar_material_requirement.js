frappe.ui.form.on("Solar Material Requirement", {
	refresh(frm) {
		if (frm.is_new()) {
			return;
		}

		frm.add_custom_button(__("Recalculate Stock"), () => {
			frappe.call({
				method: "suryasakti_solar.suryasakti_solar.doctype.solar_material_requirement.solar_material_requirement.recalculate_requirements",
				args: { mrp_name: frm.doc.name },
				freeze: true,
				callback: () => frm.reload_doc(),
			});
		});

		if (frm.doc.bom || frm.doc.sales_order) {
			frm.add_custom_button(__("Load from BOM / Order"), () => {
				frappe.call({
					method: "suryasakti_solar.suryasakti_solar.doctype.solar_material_requirement.solar_material_requirement.populate_from_bom_or_sales_order",
					args: { mrp_name: frm.doc.name },
					freeze: true,
					callback: () => frm.reload_doc(),
				});
			});
		}

		frm.add_custom_button(__("Material Request"), () => {
			frappe.call({
				method: "suryasakti_solar.suryasakti_solar.doctype.solar_material_requirement.solar_material_requirement.make_material_request",
				args: { mrp_name: frm.doc.name },
				freeze: true,
				callback(r) {
					if (r.message && r.message.material_request) {
						frappe.set_route("Form", "Material Request", r.message.material_request);
					}
				},
			});
		}, __("Create"));

		frm.add_custom_button(__("Purchase Order"), () => {
			frappe.prompt(
				{ fieldname: "supplier", label: __("Supplier"), fieldtype: "Link", options: "Supplier", reqd: 1 },
				(values) => {
					frappe.call({
						method: "suryasakti_solar.suryasakti_solar.doctype.solar_material_requirement.solar_material_requirement.make_purchase_order",
						args: { mrp_name: frm.doc.name, supplier: values.supplier },
						freeze: true,
						callback(r) {
							if (r.message && r.message.purchase_order) {
								frappe.set_route("Form", "Purchase Order", r.message.purchase_order);
							}
						},
					});
				},
				__("Select Supplier"),
				__("Create Purchase Order")
			);
		}, __("Create"));

		frm.add_custom_button(__("Material Issue"), () => {
			frappe.call({
				method: "suryasakti_solar.suryasakti_solar.doctype.solar_material_requirement.solar_material_requirement.make_material_issue",
				args: { mrp_name: frm.doc.name },
				freeze: true,
				callback(r) {
					if (r.message && r.message.stock_entry) {
						frappe.set_route("Form", "Stock Entry", r.message.stock_entry);
					}
				},
			});
		}, __("Create"));
	},
});
