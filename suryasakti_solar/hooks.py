app_name = "suryasakti_solar"
app_title = "Suryasakti Solar"
app_publisher = "Suryasakti Solar"
app_description = "Complete integrated ERP system for Suryasakti Solar"
app_email = "isha.pragyan@growgix.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
add_to_apps_screen = [
	{
		"name": "suryasakti_solar",
		"logo": "/assets/suryasakti_solar/images/suryasakti-logo.svg",
		"title": "Suryasakti Solar",
		"route": "/desk/suryasakti-overview",
		"has_permission": "suryasakti_solar.api.permissions.has_app_permission",
	}
]

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `suryasakti_solar/dock/suryasakti_solar/suryasakti_solar.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
app_include_css = "/assets/suryasakti_solar/css/suryasakti_solar.css"
# app_include_js = "/assets/suryasakti_solar/js/suryasakti_solar.js"

# include js, css files in header of web template
# web_include_css = "/assets/suryasakti_solar/css/suryasakti_solar.css"
# web_include_js = "/assets/suryasakti_solar/js/suryasakti_solar.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "suryasakti_solar/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
doctype_js = {
	"Lead": "public/js/lead.js",
	"Quotation": "public/js/quotation.js",
	"Sales Order": "public/js/sales_order.js",
	"Project": "public/js/project.js",
	"Delivery Note": "public/js/delivery_note.js",
	"Issue": "public/js/issue.js",
}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_kanban_js = {"doctype" : "public/js/doctype_kanban.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "suryasakti_solar/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "suryasakti_solar.utils.jinja_methods",
# 	"filters": "suryasakti_solar.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "suryasakti_solar.install.before_install"
after_install = "suryasakti_solar.install.after_install"
after_migrate = "suryasakti_solar.install.after_migrate"

# Uninstallation
# ------------

# before_uninstall = "suryasakti_solar.uninstall.before_uninstall"
# after_uninstall = "suryasakti_solar.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "suryasakti_solar.utils.before_app_install"
# after_app_install = "suryasakti_solar.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "suryasakti_solar.utils.before_app_uninstall"
# after_app_uninstall = "suryasakti_solar.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "suryasakti_solar.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "suryasakti_solar.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "suryasakti_solar.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["suryasakti_solar.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
	"Lead": {
		"validate": "suryasakti_solar.custom.lead.validate_solar_lead",
		"after_insert": "suryasakti_solar.custom.lead.create_lead_followup_todo",
	},
	"Quotation": {
		"validate": "suryasakti_solar.custom.sales.validate_solar_quotation",
		"on_submit": "suryasakti_solar.custom.sales.on_submit_solar_quotation",
	},
	"Sales Order": {
		"validate": "suryasakti_solar.custom.sales.validate_solar_sales_order",
		"on_submit": "suryasakti_solar.custom.sales.on_submit_solar_sales_order",
	},
	"Issue": {
		"validate": "suryasakti_solar.custom.issue.validate_solar_issue",
	},
}

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"suryasakti_solar.tasks.all"
# 	],
# 	"daily": [
# 		"suryasakti_solar.tasks.daily"
# 	],
# 	"hourly": [
# 		"suryasakti_solar.tasks.hourly"
# 	],
# 	"weekly": [
# 		"suryasakti_solar.tasks.weekly"
# 	],
# 	"monthly": [
# 		"suryasakti_solar.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "suryasakti_solar.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "suryasakti_solar.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "suryasakti_solar.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
override_doctype_dashboards = {
	"Lead": "suryasakti_solar.custom.lead.get_lead_dashboard_data",
	"Project": "suryasakti_solar.custom.sales.get_project_dashboard_data",
	"Issue": "suryasakti_solar.custom.issue.get_issue_dashboard_data",
}

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["suryasakti_solar.utils.before_request"]
# after_request = ["suryasakti_solar.utils.after_request"]

# Job Events
# ----------
# before_job = ["suryasakti_solar.utils.before_job"]
# after_job = ["suryasakti_solar.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"suryasakti_solar.auth.validate"
# ]

# on_social_login = "suryasakti_solar.auth.on_social_login"

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

