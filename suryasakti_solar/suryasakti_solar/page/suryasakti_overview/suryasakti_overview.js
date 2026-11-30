class SuryasaktiExecutiveShell {
	constructor(page) {
		this.page = page;
		this.$root = $('<div class="ss-shell"></div>').appendTo(this.page.main);
		this._setup_page_actions();
		this._setup_company_filter();
	}

	_setup_page_actions() {
		this.page.set_secondary_action(__("Refresh"), () => this.refresh());
	}

	_setup_company_filter() {
		this.company_field = this.page.add_field({
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			default: frappe.defaults.get_user_default("Company"),
			change: () => this.refresh(),
		});
	}

	refresh() {
		frappe.call({
			method: "suryasakti_solar.api.dashboard.get_executive_dashboard",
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
		this.data = data;
		const navHtml = this._render_navigation(data.navigation || []);
		const mainHtml = `
			<div class="ss-main">
				${this._render_topbar(data)}
				${this._render_kpis(data.kpis || {})}
				${this._render_chart_containers()}
				${this._render_operations_row(data)}
			</div>
		`;
		this.$root.html(`${navHtml}${mainHtml}`);
		this._render_charts(data.charts || {}, data.kpis || {});
		this._bind_events();
	}

	_render_navigation(sections) {
		const groupsHtml = sections
			.map((sec, idx) => {
				const isOverview = sec.key === "overview";
				const hasSub = (sec.items || []).length > 1;
				const subHtml = (sec.items || [])
					.map((item, subIdx) => {
						return `<a href="#" class="ss-nav-sublink" data-nav-sec="${idx}" data-nav-sub="${subIdx}">${frappe.utils.escape_html(__(item.label))}</a>`;
					})
					.join("");

				return `
					<div class="ss-nav-group ${isOverview ? "is-active is-open" : ""}" data-sec-idx="${idx}">
						<button type="button" class="ss-nav-trigger" data-nav-sec="${idx}" data-has-sub="${hasSub ? 1 : 0}">
							<span class="ss-nav-trigger-left">
								${frappe.utils.icon(sec.icon || "circle", "sm")}
								<span>${frappe.utils.escape_html(__(sec.label))}</span>
							</span>
							${hasSub ? frappe.utils.icon("chevron-right", "xs") : ""}
						</button>
						${hasSub ? `<div class="ss-nav-subitems">${subHtml}</div>` : ""}
					</div>
				`;
			})
			.join("");

		return `
			<aside class="ss-nav-panel" aria-label="${__("Suryasakti Solar Navigation")}">
				<div class="ss-brand-row">
					<img class="ss-brand-logo" src="/assets/suryasakti_solar/images/suryasakti-logo.svg" alt="Suryasakti Solar" />
					<div>
						<div class="ss-brand-title">${__("Suryasakti Solar")}</div>
						<div class="ss-brand-sub">${__("Integrated Solar ERP")}</div>
					</div>
				</div>
				<nav class="ss-nav-list">${groupsHtml}</nav>
			</aside>
		`;
	}

	_render_topbar(data) {
		const companyLabel = frappe.utils.escape_html(data.company || __("No Company Selected"));
		const userLabel = frappe.utils.escape_html(data.user_fullname || data.user || "");
		return `
			<header class="ss-topbar">
				<div class="ss-topbar-left">
					<h2 class="ss-page-title">${__("Executive Overview")}</h2>
					<span class="ss-company-pill" title="${__("Active Company")}">
						${frappe.utils.icon("building-2", "xs")}
						<span>${companyLabel}</span>
					</span>
					<span class="text-muted small">${userLabel}</span>
				</div>
				<div class="ss-topbar-actions">
					<button type="button" class="btn btn-default btn-sm ss-search-btn" title="${__("Global Search (Ctrl+K)")}">
						${frappe.utils.icon("search", "xs")} ${__("Search")}
					</button>
					<div class="btn-group">
						<button type="button" class="btn btn-sm ss-btn-primary dropdown-toggle" data-toggle="dropdown" aria-expanded="false">
							+ ${__("Quick Create")}
						</button>
						<ul class="dropdown-menu dropdown-menu-right">
							<li><a class="dropdown-item ss-qc" data-doctype="Lead" href="#">${__("New Lead")}</a></li>
							<li><a class="dropdown-item ss-qc" data-doctype="Quotation" href="#">${__("New Quotation")}</a></li>
							<li><a class="dropdown-item ss-qc" data-doctype="Sales Order" href="#">${__("New Sales Order")}</a></li>
							<li><a class="dropdown-item ss-qc" data-doctype="Project" href="#">${__("New Project")}</a></li>
							<li><a class="dropdown-item ss-qc" data-doctype="Material Request" href="#">${__("New Material Request")}</a></li>
							<li><a class="dropdown-item ss-qc" data-doctype="Delivery Note" href="#">${__("New Delivery Note")}</a></li>
							<li><a class="dropdown-item ss-qc" data-doctype="Issue" href="#">${__("New Service Request")}</a></li>
						</ul>
					</div>
				</div>
			</header>
		`;
	}

	_render_kpis(kpis) {
		const ccy = kpis.currency || "INR";
		const fmtCount = (v) => (v === null || v === undefined ? "—" : cint(v));
		const fmtMoney = (v) => (v === null || v === undefined ? "—" : format_currency(v, ccy));

		const cards = [
			{ label: __("Total Active Leads"), value: fmtCount(kpis.active_leads), sub: __("Open pipeline leads"), route: ["List", "Lead"] },
			{ label: __("New Enquiries"), value: fmtCount(kpis.new_enquiries), sub: __("Fresh incoming enquiries"), route: ["List", "Lead", { status: "Lead" }] },
			{ label: __("Confirmed Sales"), value: fmtCount(kpis.confirmed_sales_count), sub: fmtMoney(kpis.confirmed_sales_value), route: ["List", "Sales Order", { docstatus: 1 }] },
			{ label: __("Active Projects"), value: fmtCount(kpis.active_projects), sub: __("Open solar projects"), route: ["List", "Project", { status: "Open" }] },
			{ label: __("Projects Under Installation"), value: fmtCount(kpis.projects_under_installation), sub: __("With active tasks"), route: ["List", "Project", { status: "Open" }] },
			{ label: __("Pending Installations"), value: fmtCount(kpis.pending_installations), sub: __("Open installation tasks"), route: ["List", "Task"] },
			{ label: __("Inventory Valuation"), value: fmtMoney(kpis.inventory_valuation), sub: __("Warehouse stock value"), route: ["query-report", "Stock Balance"] },
			{ label: __("Low-Stock Materials"), value: fmtCount(kpis.low_stock_materials), sub: __("At or below reorder"), route: ["query-report", "Stock Balance"] },
			{ label: __("Pending Purchase Orders"), value: fmtCount(kpis.pending_purchase_orders), sub: __("Awaiting receipt/billing"), route: ["List", "Purchase Order", { docstatus: 1 }] },
			{ label: __("Pending Deliveries"), value: fmtCount(kpis.pending_deliveries), sub: __("Orders pending dispatch"), route: ["List", "Sales Order", { docstatus: 1 }] },
			{ label: __("E-Way Bills Attention"), value: fmtCount(kpis.ewaybills_attention), sub: __("Expiring or pending EWB"), route: ["List", "e-Waybill Log"] },
			{ label: __("Service Requests"), value: fmtCount(kpis.service_requests), sub: __("Open support issues"), route: ["List", "Issue"] },
			{ label: __("Revenue & Outstanding"), value: fmtMoney(kpis.revenue_total), sub: `${__("Outstanding")}: ${fmtMoney(kpis.outstanding_payments)}`, route: ["List", "Sales Invoice", { docstatus: 1 }] },
		];

		this._kpi_routes = cards.map((c) => c.route);
		const cardsHtml = cards
			.map(
				(c, idx) => `
				<button type="button" class="ss-kpi-card" data-kpi-idx="${idx}">
					<span class="ss-kpi-label">${frappe.utils.escape_html(c.label)}</span>
					<span class="ss-kpi-value">${frappe.utils.escape_html(String(c.value))}</span>
					<span class="ss-kpi-sub">${frappe.utils.escape_html(String(c.sub))}</span>
				</button>
			`
			)
			.join("");

		return `<section class="ss-kpi-grid" aria-label="${__("Executive KPIs")}">${cardsHtml}</section>`;
	}

	_render_chart_containers() {
		const defs = [
			{ id: "ss-chart-sales", title: __("Monthly Sales"), route: ["query-report", "Sales Analytics"] },
			{ id: "ss-chart-projects", title: __("Project Status"), route: ["List", "Project"] },
			{ id: "ss-chart-leads", title: __("Lead Conversion"), route: ["List", "Lead"] },
			{ id: "ss-chart-tasks", title: __("Installation & Task Progress"), route: ["List", "Task"] },
		];
		this._chart_defs = defs;
		const html = defs
			.map(
				(d, idx) => `
				<div class="ss-panel">
					<div class="ss-panel-header">
						<h3 class="ss-panel-title">${frappe.utils.escape_html(d.title)}</h3>
						<button type="button" class="btn btn-xs btn-default ss-chart-link" data-chart-idx="${idx}">${__("View")}</button>
					</div>
					<div id="${d.id}"></div>
				</div>
			`
			)
			.join("");
		return `<section class="ss-charts-grid">${html}</section>`;
	}

	_render_charts(charts, kpis) {
		const ccy = kpis.currency || "INR";
		const mountChart = (elId, series, type, isCurrency = false) => {
			const el = this.$root.find(`#${elId}`)[0];
			if (!el) {
				return;
			}
			const hasNonZero = (series.values || []).some((v) => flt(v) !== 0);
			if (!series.labels || !series.labels.length || !hasNonZero) {
				$(el).html(`<div class="ss-empty">${__("No records available yet for this chart.")}</div>`);
				return;
			}
			new frappe.Chart(el, {
				type,
				height: 220,
				colors: ["#15803d", "#16a34a", "#0284c7", "#d97706", "#dc2626"],
				data: {
					labels: series.labels,
					datasets: [{ values: series.values }],
				},
				tooltipOptions: isCurrency ? { formatTooltipY: (d) => format_currency(d, ccy) } : {},
			});
		};

		mountChart("ss-chart-sales", charts.monthly_sales || {}, "bar", true);
		mountChart("ss-chart-projects", charts.project_status || {}, "percentage", false);
		mountChart("ss-chart-leads", charts.lead_conversion || {}, "bar", false);
		mountChart("ss-chart-tasks", charts.installation_progress || {}, "bar", false);
	}

	_render_operations_row(data) {
		const activities = data.recent_activities || [];
		const tasks = data.upcoming_tasks || [];
		const alerts = data.alerts || [];

		const activitiesHtml = activities.length
			? activities
					.map(
						(a, idx) => `
					<button type="button" class="ss-list-item ss-act-item" data-act-idx="${idx}">
						<div>
							<div class="ss-item-title">${frappe.utils.escape_html(a.title)}</div>
							<div class="ss-item-meta">${frappe.utils.escape_html(a.doctype)} · ${frappe.utils.escape_html(a.name)}</div>
						</div>
						<span class="ss-badge ss-badge-green">${frappe.utils.escape_html(a.status || __("Updated"))}</span>
					</button>
				`
					)
					.join("")
			: `<div class="ss-empty">${__("No recent transactions yet.")}</div>`;

		const tasksHtml = tasks.length
			? tasks
					.map(
						(t, idx) => `
					<button type="button" class="ss-list-item ss-task-item" data-task-idx="${idx}">
						<div>
							<div class="ss-item-title">${frappe.utils.escape_html(t.subject || t.name)}</div>
							<div class="ss-item-meta">${frappe.utils.escape_html(t.project || __("No Project"))} · ${frappe.utils.escape_html(t.exp_end_date || __("No Due Date"))}</div>
						</div>
						<span class="ss-badge ss-badge-info">${frappe.utils.escape_html(t.status)}</span>
					</button>
				`
					)
					.join("")
			: `<div class="ss-empty">${__("No upcoming tasks scheduled.")}</div>`;

		const alertsHtml = alerts.length
			? alerts
					.map(
						(al, idx) => `
					<button type="button" class="ss-list-item ss-alert-item" data-alert-idx="${idx}">
						<div>
							<div class="ss-item-title">${frappe.utils.escape_html(al.title)}</div>
							<div class="ss-item-meta">${frappe.utils.escape_html(al.detail)}</div>
						</div>
						<span class="ss-badge ss-badge-${frappe.utils.escape_html(al.severity || "info")}">${frappe.utils.escape_html((al.severity || "info").toUpperCase())}</span>
					</button>
				`
					)
					.join("")
			: `<div class="ss-empty">${__("No alerts requiring attention.")}</div>`;

		return `
			<section class="ss-ops-grid">
				<div class="ss-panel">
					<div class="ss-panel-header"><h3 class="ss-panel-title">${__("Recent Activities")}</h3></div>
					<div class="ss-list">${activitiesHtml}</div>
				</div>
				<div class="ss-panel">
					<div class="ss-panel-header"><h3 class="ss-panel-title">${__("Upcoming Tasks")}</h3></div>
					<div class="ss-list">${tasksHtml}</div>
				</div>
				<div class="ss-panel">
					<div class="ss-panel-header"><h3 class="ss-panel-title">${__("Alerts Requiring Attention")}</h3></div>
					<div class="ss-list">${alertsHtml}</div>
				</div>
			</section>
		`;
	}

	_navigate(route) {
		if (!route || !route.length) {
			return;
		}
		if (route[0] === "List" && route.length === 3 && typeof route[2] === "object") {
			frappe.route_options = route[2];
			frappe.set_route("List", route[1]);
			return;
		}
		frappe.set_route(...route);
	}

	_bind_events() {
		const sections = this.data.navigation || [];

		this.$root.find(".ss-nav-trigger").on("click", (e) => {
			const $btn = $(e.currentTarget);
			const idx = cint($btn.attr("data-nav-sec"));
			const hasSub = cint($btn.attr("data-has-sub")) === 1;
			const $group = $btn.closest(".ss-nav-group");
			if (hasSub) {
				$group.toggleClass("is-open");
				return;
			}
			const sec = sections[idx];
			if (sec) {
				this._navigate(sec.route);
			}
		});

		this.$root.find(".ss-nav-sublink").on("click", (e) => {
			e.preventDefault();
			const $el = $(e.currentTarget);
			const sec = sections[cint($el.attr("data-nav-sec"))];
			const item = sec && sec.items[cint($el.attr("data-nav-sub"))];
			if (item) {
				this._navigate(item.route);
			}
		});

		this.$root.find(".ss-search-btn").on("click", () => {
			$("#navbar-search").focus();
		});

		this.$root.find(".ss-qc").on("click", (e) => {
			e.preventDefault();
			const doctype = $(e.currentTarget).attr("data-doctype");
			if (doctype) {
				frappe.new_doc(doctype);
			}
		});

		this.$root.find(".ss-kpi-card").on("click", (e) => {
			const idx = cint($(e.currentTarget).attr("data-kpi-idx"));
			this._navigate(this._kpi_routes[idx]);
		});

		this.$root.find(".ss-chart-link").on("click", (e) => {
			const idx = cint($(e.currentTarget).attr("data-chart-idx"));
			const def = this._chart_defs[idx];
			if (def) {
				this._navigate(def.route);
			}
		});

		this.$root.find(".ss-act-item").on("click", (e) => {
			const idx = cint($(e.currentTarget).attr("data-act-idx"));
			const item = (this.data.recent_activities || [])[idx];
			if (item) {
				frappe.set_route("Form", item.doctype, item.name);
			}
		});

		this.$root.find(".ss-task-item").on("click", (e) => {
			const idx = cint($(e.currentTarget).attr("data-task-idx"));
			const task = (this.data.upcoming_tasks || [])[idx];
			if (task) {
				frappe.set_route("Form", "Task", task.name);
			}
		});

		this.$root.find(".ss-alert-item").on("click", (e) => {
			const idx = cint($(e.currentTarget).attr("data-alert-idx"));
			const alert = (this.data.alerts || [])[idx];
			if (alert) {
				this._navigate(alert.route);
			}
		});
	}
}

frappe.pages["suryasakti-overview"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("Suryasakti Solar"),
		single_column: true,
	});
	wrapper.suryasakti_shell = new SuryasaktiExecutiveShell(page);
};

frappe.pages["suryasakti-overview"].on_page_show = function (wrapper) {
	if (wrapper.suryasakti_shell) {
		wrapper.suryasakti_shell.refresh();
	}
};
