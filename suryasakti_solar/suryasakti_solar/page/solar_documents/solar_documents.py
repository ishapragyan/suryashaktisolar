import frappe

from suryasakti_solar.api.permissions import require_suryasakti_access

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")
SOLAR_DOCTYPES = (
	"Solar Project",
	"Solar Site Survey",
	"Solar Installation",
	"Installation Inspection",
	"Solar Commissioning",
	"Solar Handover",
	"Solar Service Visit",
	"Quotation",
	"Sales Order",
	"Delivery Note",
	"Solar E-Way Bill",
)


@frappe.whitelist()
def get_documents_and_photos(project=None, category=None):
	"""Return permission-aware File attachments across solar projects and operations."""
	require_suryasakti_access()
	frappe.has_permission("File", "read", throw=True)

	target_doctypes = [category] if category and category in SOLAR_DOCTYPES else list(SOLAR_DOCTYPES)
	filters = {"attached_to_doctype": ["in", target_doctypes]}

	if project:
		frappe.get_doc("Solar Project", project).check_permission("read")
		allowed_names = {project}
		for dt, proj_field in (
			("Solar Site Survey", "project"),
			("Solar Installation", "project"),
			("Installation Inspection", "project"),
			("Solar Commissioning", "project"),
			("Solar Handover", "project"),
			("Solar Service Visit", "project"),
			("Sales Order", "solar_project"),
			("Delivery Note", "solar_project"),
			("Solar E-Way Bill", "project"),
			("Quotation", "solar_project"),
		):
			if frappe.db.exists("DocType", dt):
				allowed_names.update(frappe.get_all(dt, filters={proj_field: project}, pluck="name"))
		filters["attached_to_name"] = ["in", list(allowed_names)]

	files = frappe.get_list(
		"File",
		filters=filters,
		fields=["name", "file_name", "file_url", "attached_to_doctype", "attached_to_name", "creation", "owner"],
		order_by="creation desc",
		limit=120,
	)

	photos = [f for f in files if (f.file_name or "").lower().endswith(IMAGE_EXTENSIONS)]
	documents = [f for f in files if not (f.file_name or "").lower().endswith(IMAGE_EXTENSIONS)]
	return {"photos": photos, "documents": documents}
