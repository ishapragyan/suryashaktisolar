frappe.provide("suryasakti_solar.sidebar");

suryasakti_solar.sidebar._explicitly_collapsed = false;

suryasakti_solar.sidebar.sync_state = function () {
	const sb = frappe.app && frappe.app.sidebar;
	if (!sb) {
		return;
	}

	document.body.dataset.ssModule = sb.current_module || "";

	const page = typeof sb.current_page === "function" ? sb.current_page() : null;
	if (!frappe.is_mobile() && (!page || !page.hide_sidebar) && !suryasakti_solar.sidebar._explicitly_collapsed) {
		sb.folded_for_page = false;
		try {
			if (localStorage.getItem("desk-sidebar-collapsed") === "1") {
				localStorage.setItem("desk-sidebar-collapsed", "0");
			}
		} catch (e) {
			// Ignore localStorage unavailability
		}
		if (!sb.sidebar_expanded && typeof sb.open === "function") {
			sb.open();
		}
	}

	if (sb.current_module !== "Suryasakti Solar") {
		return;
	}

	if (typeof sb.highlight_active_item === "function") {
		sb.highlight_active_item();
	}

	if (!sb.active_item) {
		return;
	}
	const activeEl = sb.active_item.get(0);
	if (!activeEl) {
		return;
	}
	let activeSectionLabel = null;
	$(".body-sidebar .section-item").each((_, el) => {
		if (el.contains(activeEl)) {
			activeSectionLabel = el.dataset.id;
		}
	});
	if (!activeSectionLabel) {
		return;
	}
	const section = sb.get_item(activeSectionLabel);
	if (section && sb.sidebar_expanded && section.collapsed) {
		section.open();
	}
	try {
		const raw = localStorage.getItem("section-breaks-state");
		const state = raw ? JSON.parse(raw) : {};
		if (!state["Suryasakti Solar"]) {
			state["Suryasakti Solar"] = {};
		}
		if (state["Suryasakti Solar"][activeSectionLabel] !== false) {
			state["Suryasakti Solar"][activeSectionLabel] = false;
			localStorage.setItem("section-breaks-state", JSON.stringify(state));
		}
	} catch (e) {
		// Ignore localStorage unavailability
	}
};

$(document).on("click", ".sidebar-collapse-arrow, .sidebar-edge, .sidebar-toggle-btn", () => {
	setTimeout(() => {
		const sb = frappe.app && frappe.app.sidebar;
		if (sb && !frappe.is_mobile()) {
			suryasakti_solar.sidebar._explicitly_collapsed = !sb.sidebar_expanded;
		}
	}, 0);
});

$(document).on("sidebar_setup page-change", () => {
	setTimeout(suryasakti_solar.sidebar.sync_state, 0);
});

$(() => {
	setTimeout(suryasakti_solar.sidebar.sync_state, 50);
});

if (frappe.router && typeof frappe.router.on === "function") {
	frappe.router.on("change", () => {
		setTimeout(suryasakti_solar.sidebar.sync_state, 0);
	});
}
