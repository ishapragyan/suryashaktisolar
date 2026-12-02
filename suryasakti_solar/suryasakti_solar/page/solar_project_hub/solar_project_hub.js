const HUB_TABS = [
	{ key: "overview", label: "1. Overview" },
	{ key: "customer", label: "2. Customer" },
	{ key: "materials", label: "3. Materials" },
	{ key: "procurement", label: "4. Procurement" },
	{ key: "installation", label: "5. Installation" },
	{ key: "logistics", label: "6. Logistics" },
	{ key: "documents", label: "7. Documents" },
	{ key: "photos", label: "8. Photos" },
	{ key: "financials", label: "9. Financials" },
	{ key: "activity", label: "10. Activity History" },
];

class SolarProjectHub {
	constructor(page) {
		this.page = page;
		this.active_tab = "overview";
		this.$root = $('<div class="ss-hub"></div>').appendTo(this.page.main);
		this.project_field = this.page.add_field({
			fieldname: "project",
			label: __("Solar Project"),
			fieldtype: "Link",
			options: "Solar Project",
			change: () => this.refresh(),
		});
		this.page.set_secondary_action(__("Open Solar Project Form"), () => {
			const project = this.project_field.get_value();
			if (project) {
				frappe.set_route("Form", "Solar Project", project);
			}
		});
	}

	async apply_route_options() {
		if (frappe.route_options && frappe.route_options.project) {
			const project = frappe.route_options.project;
			frappe.route_options = null;
			await this.project_field.set_value(project);
			return;
		}
		if (!this.project_field.get_value()) {
			const r = await frappe.db.get_list("Solar Project", {
				fields: ["name"],
				order_by: "modified desc",
				limit: 1,
			});
			if (r && r.length) {
				await this.project_field.set_value(r[0].name);
			}
		}
	}

	refresh() {
		const project = this.project_field.get_value();
		if (!project) {
			this.$root.html(`<div class="ss-empty">${__("Select a Solar Project to view its 360° details.")}</div>`);
			return;
		}
		frappe.call({
			method: "suryasakti_solar.api.project_hub.get_project_hub_data",
			args: { project },
			freeze: true,
			callback: (r) => {
				if (r.message) {
					this.data = r.message;
					this.render();
				}
			},
		});
	}

	render() {
		const p = this.data.project;
		const hero = `
			<section class="ss-hub-hero">
				<div>
					<h2 class="ss-hub-title">${frappe.utils.escape_html(p.project_name)} <span class="text-muted">(${frappe.utils.escape_html(p.name)})</span></h2>
					<div class="ss-hub-sub">
						${__("Stage")}: <strong>${frappe.utils.escape_html(p.solar_project_stage)}</strong> ·
						${__("Capacity")}: <strong>${flt(p.system_capacity_kw, 2)} kW</strong> ·
						${__("Progress")}: <strong>${flt(p.percent_complete, 1)}%</strong>
					</div>
				</div>
				<div>
					<span class="ss-badge ss-badge-green">${frappe.utils.escape_html(p.status)}</span>
				</div>
			</section>
		`;
		const tabsHtml = HUB_TABS.map(
			(t) => `<button type="button" class="ss-hub-tab ${this.active_tab === t.key ? "is-active" : ""}" data-tab="${t.key}">${__(t.label)}</button>`
		).join("");

		this.$root.html(`${hero}<nav class="ss-hub-tabs">${tabsHtml}</nav><div class="ss-hub-body">${this._render_tab()}</div>`);
		this.$root.find(".ss-hub-tab").on("click", (e) => {
			this.active_tab = $(e.currentTarget).attr("data-tab");
			this.render();
		});
	}

	_table(headers, rows, doctype) {
		if (!rows || !rows.length) {
			return `<div class="ss-empty">${__("No linked records yet.")}</div>`;
		}
		const th = headers.map((h) => `<th>${frappe.utils.escape_html(h.label)}</th>`).join("");
		const body = rows
			.map((row) => {
				const tds = headers
					.map((h, i) => {
						const raw = row[h.field] ?? "-";
						const val = h.currency ? format_currency(raw, this.data.currency) : frappe.utils.escape_html(String(raw));
						if (i === 0 && doctype) {
							return `<td><a href="${frappe.utils.escape_html(frappe.utils.get_form_link(doctype, row.name))}">${val}</a></td>`;
						}
						return `<td>${val}</td>`;
					})
					.join("");
				return `<tr>${tds}</tr>`;
			})
			.join("");
		return `<table class="ss-hub-table"><thead><tr>${th}</tr></thead><tbody>${body}</tbody></table>`;
	}

	_render_tab() {
		const d = this.data;
		const p = d.project;
		switch (this.active_tab) {
			case "overview":
				return `
					<div class="ss-hub-grid">
						<div class="ss-hub-stat"><div class="ss-kpi-label">${__("Customer")}</div><div class="ss-item-title">${frappe.utils.escape_html(p.customer || __("Not Assigned"))}</div></div>
						<div class="ss-hub-stat"><div class="ss-kpi-label">${__("Contract Value")}</div><div class="ss-item-title">${format_currency(p.contract_value, d.currency)}</div></div>
						<div class="ss-hub-stat"><div class="ss-kpi-label">${__("Pending Tasks")}</div><div class="ss-item-title">${cint(p.pending_tasks)}</div></div>
						<div class="ss-hub-stat"><div class="ss-kpi-label">${__("Outstanding Payments")}</div><div class="ss-item-title">${format_currency(p.outstanding_payments, d.currency)}</div></div>
						<div class="ss-hub-stat"><div class="ss-kpi-label">${__("Start Date")}</div><div class="ss-item-title">${frappe.utils.escape_html(p.expected_start_date || "-")}</div></div>
						<div class="ss-hub-stat"><div class="ss-kpi-label">${__("Expected Completion")}</div><div class="ss-item-title">${frappe.utils.escape_html(p.expected_end_date || "-")}</div></div>
					</div>
				`;
			case "customer":
				return `
					<div class="ss-panel mb-3">
						<h4>${__("Customer & Site")}</h4>
						<p>${d.customer ? `${frappe.utils.escape_html(d.customer.customer_name)} (${frappe.utils.escape_html(d.customer.mobile_no || d.customer.email_id || "-")})` : __("No customer linked yet.")}</p>
						<p class="text-muted small">${d.site_address ? frappe.utils.escape_html(`${d.site_address.address_line1 || ""}, ${d.site_address.city || ""}, ${d.site_address.state || ""} ${d.site_address.pincode || ""}`) : ""}</p>
					</div>
					${this._table([{ label: __("Survey"), field: "name" }, { label: __("Date"), field: "survey_date" }, { label: __("Capacity (kW)"), field: "recommended_capacity_kw" }, { label: __("Status"), field: "survey_status" }], d.surveys, "Solar Site Survey")}
				`;
			case "materials":
				return `
					${this._table([{ label: __("Material Plan"), field: "name" }, { label: __("Sales Order"), field: "sales_order" }, { label: __("Required By"), field: "required_by_date" }, { label: __("Status"), field: "status" }], d.material_planning, "Solar Material Requirement")}
					<div class="mt-3">${this._table([{ label: __("Material Request"), field: "name" }, { label: __("Type"), field: "material_request_type" }, { label: __("Date"), field: "transaction_date" }, { label: __("Status"), field: "status" }], d.material_requests, "Material Request")}</div>
					<div class="mt-3">${this._table([{ label: __("Stock Entry"), field: "name" }, { label: __("Purpose"), field: "stock_entry_type" }, { label: __("Date"), field: "posting_date" }, { label: __("Value"), field: "total_outgoing_value", currency: true }], d.stock_entries, "Stock Entry")}</div>
				`;
			case "procurement":
				return `
					${this._table([{ label: __("Purchase Order"), field: "name" }, { label: __("Supplier"), field: "supplier_name" }, { label: __("Date"), field: "transaction_date" }, { label: __("Grand Total"), field: "grand_total", currency: true }, { label: __("Status"), field: "status" }], d.purchase_orders, "Purchase Order")}
					<div class="mt-3">${this._table([{ label: __("Purchase Receipt"), field: "name" }, { label: __("Supplier"), field: "supplier_name" }, { label: __("Date"), field: "posting_date" }, { label: __("Grand Total"), field: "grand_total", currency: true }], d.purchase_receipts, "Purchase Receipt")}</div>
				`;
			case "installation":
				return `
					${this._table([{ label: __("Solar Installation"), field: "name" }, { label: __("Stage"), field: "stage" }, { label: __("Progress %"), field: "completion_percentage" }, { label: __("Start Date"), field: "installation_date" }], d.installations, "Solar Installation")}
					<div class="mt-3">${this._table([{ label: __("QC Inspection"), field: "name" }, { label: __("Installation"), field: "installation" }, { label: __("Date"), field: "inspection_date" }, { label: __("Result"), field: "inspection_result" }], d.inspections, "Installation Inspection")}</div>
					<div class="mt-3">${this._table([{ label: __("Commissioning"), field: "name" }, { label: __("Installation"), field: "installation" }, { label: __("Date"), field: "commissioning_date" }, { label: __("Grid Sync"), field: "grid_sync_status" }, { label: __("Status"), field: "status" }], d.commissionings, "Solar Commissioning")}</div>
					<div class="mt-3">${this._table([{ label: __("Customer Handover"), field: "name" }, { label: __("Installation"), field: "installation" }, { label: __("Date"), field: "handover_date" }, { label: __("Signed Off"), field: "customer_signoff" }, { label: __("Status"), field: "status" }], d.handovers, "Solar Handover")}</div>
					<div class="mt-3">${this._table([{ label: __("Task"), field: "name" }, { label: __("Subject"), field: "subject" }, { label: __("Status"), field: "status" }, { label: __("Progress %"), field: "progress" }, { label: __("Due Date"), field: "exp_end_date" }], d.tasks, "Task")}</div>
				`;
			case "logistics":
				return `
					${this._table([{ label: __("Solar E-Way Bill"), field: "name" }, { label: __("Delivery Note"), field: "delivery_note" }, { label: __("E-Way Bill No."), field: "e_waybill_number" }, { label: __("Valid Upto"), field: "valid_upto" }, { label: __("Status"), field: "status" }], d.solar_eway_bills, "Solar E-Way Bill")}
					<div class="mt-3">${this._table([{ label: __("Delivery Note"), field: "name" }, { label: __("Customer"), field: "customer_name" }, { label: __("Date"), field: "posting_date" }, { label: __("E-Way Bill"), field: "ewaybill" }, { label: __("Status"), field: "status" }], d.delivery_notes, "Delivery Note")}</div>
					<div class="mt-3">${this._table([{ label: __("e-Waybill Log"), field: "name" }, { label: __("Reference"), field: "reference_name" }, { label: __("Created On"), field: "created_on" }, { label: __("Valid Upto"), field: "valid_upto" }], d.ewaybills, "e-Waybill Log")}</div>
				`;
			case "documents":
				return this._table([{ label: __("File"), field: "file_name" }, { label: __("Source"), field: "attached_to_doctype" }, { label: __("Record"), field: "attached_to_name" }, { label: __("Uploaded"), field: "creation" }], d.documents, "File");
			case "photos":
				if (!d.photos || !d.photos.length) {
					return `<div class="ss-empty">${__("No site or installation photos uploaded yet.")}</div>`;
				}
				return `<div class="ss-photo-grid">${d.photos.map((ph) => `<div class="ss-photo-card"><img src="${frappe.utils.escape_html(ph.file_url)}" alt="${frappe.utils.escape_html(ph.file_name)}" /><div class="ss-photo-cap">${frappe.utils.escape_html(ph.file_name)}</div></div>`).join("")}</div>`;
			case "financials":
				return `
					<div class="ss-hub-grid mb-3">
						<div class="ss-hub-stat"><div class="ss-kpi-label">${__("Invoiced Revenue")}</div><div class="ss-item-title">${format_currency(p.invoiced_total, d.currency)}</div></div>
						<div class="ss-hub-stat"><div class="ss-kpi-label">${__("Purchase Expenses")}</div><div class="ss-item-title">${format_currency(p.expense_total, d.currency)}</div></div>
						<div class="ss-hub-stat"><div class="ss-kpi-label">${__("Receivable Outstanding")}</div><div class="ss-item-title">${format_currency(p.outstanding_payments, d.currency)}</div></div>
					</div>
					${this._table([{ label: __("Sales Invoice"), field: "name" }, { label: __("Date"), field: "posting_date" }, { label: __("Grand Total"), field: "grand_total", currency: true }, { label: __("Outstanding"), field: "outstanding_amount", currency: true }, { label: __("Status"), field: "status" }], d.sales_invoices, "Sales Invoice")}
					<div class="mt-3">${this._table([{ label: __("Purchase Invoice"), field: "name" }, { label: __("Supplier"), field: "supplier_name" }, { label: __("Date"), field: "posting_date" }, { label: __("Grand Total"), field: "grand_total", currency: true }, { label: __("Outstanding"), field: "outstanding_amount", currency: true }, { label: __("Status"), field: "status" }], d.purchase_invoices, "Purchase Invoice")}</div>
				`;
			case "activity":
				return this._table([{ label: __("Version"), field: "name" }, { label: __("Changed By"), field: "owner" }, { label: __("Timestamp"), field: "creation" }], d.activity, "Version");
			default:
				return "";
		}
	}
}

frappe.pages["solar-project-hub"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("Solar Project 360° Hub"),
		single_column: true,
	});
	wrapper.project_hub = new SolarProjectHub(page);
};

frappe.pages["solar-project-hub"].on_page_show = async function (wrapper) {
	if (wrapper.project_hub) {
		await wrapper.project_hub.apply_route_options();
		wrapper.project_hub.refresh();
	}
};
