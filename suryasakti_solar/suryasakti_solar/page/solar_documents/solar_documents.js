class SolarDocumentsGallery {
	constructor(page) {
		this.page = page;
		this.$root = $('<div class="ss-hub"></div>').appendTo(this.page.main);
		this.project_field = this.page.add_field({
			fieldname: "project",
			label: __("Solar Project"),
			fieldtype: "Link",
			options: "Solar Project",
			change: () => this.refresh(),
		});
		this.category_field = this.page.add_field({
			fieldname: "category",
			label: __("Record Type"),
			fieldtype: "Select",
			options: "\nSolar Project\nSolar Site Survey\nSolar Installation\nInstallation Inspection\nSolar Commissioning\nSolar Handover\nSolar Service Visit\nQuotation\nSales Order\nDelivery Note\nSolar E-Way Bill",
			change: () => this.refresh(),
		});
		this.page.set_secondary_action(__("Refresh"), () => this.refresh());
	}

	refresh() {
		frappe.call({
			method: "suryasakti_solar.suryasakti_solar.page.solar_documents.solar_documents.get_documents_and_photos",
			args: {
				project: this.project_field.get_value() || null,
				category: this.category_field.get_value() || null,
			},
			freeze: true,
			callback: (r) => {
				if (r.message) {
					this.render(r.message);
				}
			},
		});
	}

	render(data) {
		const photos = data.photos || [];
		const docs = data.documents || [];

		const photoHtml = photos.length
			? `<div class="ss-photo-grid">${photos
					.map(
						(p) => `
					<a class="ss-photo-card" href="${frappe.utils.escape_html(p.file_url)}" target="_blank" rel="noopener">
						<img src="${frappe.utils.escape_html(p.file_url)}" alt="${frappe.utils.escape_html(p.file_name)}" />
						<div class="ss-photo-cap">
							<div class="ss-item-title">${frappe.utils.escape_html(p.file_name)}</div>
							<div class="ss-item-meta">${frappe.utils.escape_html(p.attached_to_doctype)} · ${frappe.utils.escape_html(p.attached_to_name)}</div>
						</div>
					</a>
				`
					)
					.join("")}</div>`
			: `<div class="ss-empty">${__("No site or installation photographs attached yet.")}</div>`;

		const docRows = docs.length
			? docs
					.map(
						(d) => `
					<tr>
						<td><a href="${frappe.utils.escape_html(d.file_url)}" target="_blank" rel="noopener">${frappe.utils.escape_html(d.file_name)}</a></td>
						<td>${frappe.utils.escape_html(d.attached_to_doctype || "-")}</td>
						<td>${frappe.utils.escape_html(d.attached_to_name || "-")}</td>
						<td>${frappe.utils.escape_html(String(d.creation || ""))}</td>
					</tr>
				`
					)
					.join("")
			: `<tr><td colspan="4" class="text-muted text-center">${__("No documents attached yet.")}</td></tr>`;

		this.$root.html(`
			<div class="ss-panel">
				<div class="ss-panel-header"><h3 class="ss-panel-title">${__("Photo Gallery")} (${photos.length})</h3></div>
				${photoHtml}
			</div>
			<div class="ss-panel">
				<div class="ss-panel-header"><h3 class="ss-panel-title">${__("Documents & Reports")} (${docs.length})</h3></div>
				<table class="ss-hub-table">
					<thead><tr><th>${__("File")}</th><th>${__("Category")}</th><th>${__("Linked Record")}</th><th>${__("Uploaded")}</th></tr></thead>
					<tbody>${docRows}</tbody>
				</table>
			</div>
		`);
	}
}

frappe.pages["solar-documents"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("Documents & Photo Gallery"),
		single_column: true,
	});
	wrapper.docs_gallery = new SolarDocumentsGallery(page);
};

frappe.pages["solar-documents"].on_page_show = function (wrapper) {
	if (wrapper.docs_gallery) {
		wrapper.docs_gallery.refresh();
	}
};
