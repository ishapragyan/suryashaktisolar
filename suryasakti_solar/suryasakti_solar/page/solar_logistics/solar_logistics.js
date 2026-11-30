class SolarLogisticsDashboard {
	constructor(page) {
		this.page = page;
		this.$root = $('<div class="ss-log-page"></div>').appendTo(this.page.main);
		this.company_field = this.page.add_field({
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			default: frappe.defaults.get_user_default("Company"),
			change: () => this.refresh(),
		});
		this.page.set_primary_action(__("New E-Way Bill"), () => frappe.new_doc("Solar E-Way Bill"), "add");
		this.page.set_secondary_action(__("Refresh"), () => this.refresh());
	}

	refresh() {
		frappe.call({
			method: "suryasakti_solar.suryasakti_solar.page.solar_logistics.solar_logistics.get_logistics_dashboard",
			args: { company: this.company_field.get_value() || null },
			freeze: true,
			callback: (r) => {
				if (r.message) {
					this.render(r.message);
				}
			},
		});
	}

	render(data) {
		const banner = data.live_ready
			? `<div class="ss-log-banner is-live">${__("India Compliance Live GST / E-Way Bill API is configured.")}</div>`
			: `<div class="ss-log-banner is-demo"><strong>${__("DEMO MODE ACTIVE")}:</strong> ${frappe.utils.escape_html(data.live_reason || "")} ${__("Simulated numbers are marked DEMO-EWB and never submitted to government portals.")}</div>`;

		const c = data.counts || {};
		const kpis = [
			["Total E-Way Bills", c.total, []],
			["Draft", c.Draft, { status: "Draft" }],
			["Pending Generation", c["Pending Generation"], {}],
			["Generated", c.Generated, {}],
			["Active", c.Active, {}],
			["Expiring Soon", c["Expiring Soon"], {}],
			["Expired", c.Expired, { status: "Expired" }],
			["Cancelled", c.Cancelled, { status: "Cancelled" }],
			["Failed", c.Failed, { status: "Failed" }],
		];

		this._kpi_filters = kpis.map((k) => k[2]);
		const kpiHtml = kpis
			.map(
				([label, val], idx) => `
				<button type="button" class="ss-kpi-card ss-log-kpi" data-idx="${idx}">
					<span class="ss-kpi-label">${frappe.utils.escape_html(__(label))}</span>
					<span class="ss-kpi-value">${cint(val)}</span>
				</button>
			`
			)
			.join("");

		const ewbRows = (data.eway_bills || []).length
			? data.eway_bills
					.map(
						(e) => `
					<tr>
						<td><a href="${frappe.utils.escape_html(frappe.utils.get_form_link("Solar E-Way Bill", e.name))}">${frappe.utils.escape_html(e.name)}</a></td>
						<td>${frappe.utils.escape_html(e.party_name || "-")}</td>
						<td>${e.delivery_note ? `<a href="${frappe.utils.escape_html(frappe.utils.get_form_link("Delivery Note", e.delivery_note))}">${frappe.utils.escape_html(e.delivery_note)}</a>` : "-"}</td>
						<td>${frappe.utils.escape_html(e.e_waybill_number || "-")} ${e.is_demo_simulated ? '<span class="ss-badge ss-badge-warning">DEMO</span>' : ""}</td>
						<td>${frappe.utils.escape_html(e.status)}</td>
					</tr>
				`
					)
					.join("")
			: `<tr><td colspan="5" class="text-muted text-center">${__("No Solar E-Way Bill records yet.")}</td></tr>`;

		const dnRows = (data.pending_delivery_notes || []).length
			? data.pending_delivery_notes
					.map(
						(dn) => `
					<tr>
						<td><a href="${frappe.utils.escape_html(frappe.utils.get_form_link("Delivery Note", dn.name))}">${frappe.utils.escape_html(dn.name)}</a></td>
						<td>${frappe.utils.escape_html(dn.customer_name || "-")}</td>
						<td>${frappe.utils.escape_html(dn.posting_date || "-")}</td>
						<td>${format_currency(dn.base_grand_total)}</td>
						<td><button type="button" class="btn btn-xs btn-primary ss-create-ewb" data-dn="${frappe.utils.escape_html(dn.name)}">${__("Prepare E-Way Bill")}</button></td>
					</tr>
				`
					)
					.join("")
			: `<tr><td colspan="5" class="text-muted text-center">${__("No submitted Delivery Notes awaiting E-Way Bill preparation.")}</td></tr>`;

		this.$root.html(`
			${banner}
			<section class="ss-kpi-grid">${kpiHtml}</section>
			<div class="ss-panel">
				<div class="ss-panel-header"><h3 class="ss-panel-title">${__("Recent Solar E-Way Bills")}</h3></div>
				<table class="ss-hub-table">
					<thead><tr><th>${__("ID")}</th><th>${__("Party")}</th><th>${__("Delivery Note")}</th><th>${__("E-Way Bill No.")}</th><th>${__("Status")}</th></tr></thead>
					<tbody>${ewbRows}</tbody>
				</table>
			</div>
			<div class="ss-panel">
				<div class="ss-panel-header"><h3 class="ss-panel-title">${__("Submitted Delivery Notes Awaiting E-Way Bill")}</h3></div>
				<table class="ss-hub-table">
					<thead><tr><th>${__("Delivery Note")}</th><th>${__("Customer")}</th><th>${__("Posting Date")}</th><th>${__("Value")}</th><th>${__("Action")}</th></tr></thead>
					<tbody>${dnRows}</tbody>
				</table>
			</div>
		`);

		this.$root.find(".ss-log-kpi").on("click", (e) => {
			const filters = this._kpi_filters[cint($(e.currentTarget).attr("data-idx"))];
			frappe.route_options = Array.isArray(filters) ? null : filters;
			frappe.set_route("List", "Solar E-Way Bill");
		});

		this.$root.find(".ss-create-ewb").on("click", (e) => {
			const dn = $(e.currentTarget).attr("data-dn");
			frappe.call({
				method: "suryasakti_solar.suryasakti_solar.doctype.solar_e_way_bill.solar_e_way_bill.make_solar_eway_bill_from_delivery_note",
				args: { delivery_note_name: dn },
				freeze: true,
				callback(r) {
					if (r.message && r.message.solar_eway_bill) {
						frappe.set_route("Form", "Solar E-Way Bill", r.message.solar_eway_bill);
					}
				},
			});
		});
	}
}

frappe.pages["solar-logistics"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("Logistics & E-Way Bills"),
		single_column: true,
	});
	wrapper.logistics_board = new SolarLogisticsDashboard(page);
};

frappe.pages["solar-logistics"].on_page_show = function (wrapper) {
	if (wrapper.logistics_board) {
		wrapper.logistics_board.refresh();
	}
};
