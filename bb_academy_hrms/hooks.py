app_name = "bb_academy_hrms"
app_title = "BB_Academy_HRMS"
app_publisher = "Maha Raja"
app_description = "This App is used for Tuition HRMS Payroll"
app_email = "vijaymaharajan38@gmail.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "bb_academy_hrms",
# 		"logo": "/assets/bb_academy_hrms/logo.png",
# 		"title": "BB_Academy_HRMS",
# 		"route": "/bb_academy_hrms",
# 		"has_permission": "bb_academy_hrms.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/bb_academy_hrms/css/bb_academy_hrms.css"
# app_include_js = "/assets/bb_academy_hrms/js/bb_academy_hrms.js"

# include js, css files in header of web template
# web_include_css = "/assets/bb_academy_hrms/css/bb_academy_hrms.css"
# web_include_js = "/assets/bb_academy_hrms/js/bb_academy_hrms.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "bb_academy_hrms/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "bb_academy_hrms/public/icons.svg"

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

# Jinja
# ----------

# add methods and filters to jinja environment
jinja = {"methods": ["bb_academy_hrms.utils.letters.bb_logo_data_uri"]}

# Installation
# ------------

# before_install = "bb_academy_hrms.install.before_install"
# after_install = "bb_academy_hrms.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "bb_academy_hrms.uninstall.before_uninstall"
# after_uninstall = "bb_academy_hrms.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "bb_academy_hrms.utils.before_app_install"
# after_app_install = "bb_academy_hrms.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "bb_academy_hrms.utils.before_app_uninstall"
# after_app_uninstall = "bb_academy_hrms.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "bb_academy_hrms.notifications.get_notification_config"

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

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"bb_academy_hrms.tasks.all"
# 	],
# 	"daily": [
# 		"bb_academy_hrms.tasks.daily"
# 	],
# 	"hourly": [
# 		"bb_academy_hrms.tasks.hourly"
# 	],
# 	"weekly": [
# 		"bb_academy_hrms.tasks.weekly"
# 	],
# 	"monthly": [
# 		"bb_academy_hrms.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "bb_academy_hrms.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "bb_academy_hrms.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "bb_academy_hrms.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["bb_academy_hrms.utils.before_request"]
# after_request = ["bb_academy_hrms.utils.after_request"]

# Job Events
# ----------
# before_job = ["bb_academy_hrms.utils.before_job"]
# after_job = ["bb_academy_hrms.utils.after_job"]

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
# 	"bb_academy_hrms.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []


# BB HR (Vue PWA at /bbhr) ------------------------------------------------------

# Employee form: pick the shift timing(s) right after a new employee is saved
doctype_js = {
	"Employee": "public/js/employee.js",
	# Hiring flow: Job Offer → Appointment Letter / Employee Onboarding → Employee → Training Event
	"Job Offer": "public/js/job_offer.js",
	"Job Applicant": "public/js/job_applicant.js",
	"Employee Onboarding": "public/js/employee_onboarding.js",
}

after_install = "bb_academy_hrms.setup.install.after_install"
after_migrate = "bb_academy_hrms.setup.install.after_migrate"

# Portal sidebar (/me): one link per installed app's workspace instead of ERPNext pages.
update_website_context = ["bb_academy_hrms.utils.portal.update_website_context"]

website_route_rules = [
	{"from_route": "/bbhr/<path:app_path>", "to_route": "bbhr"},
]

# BB Academy's own job application form (web form "bb-job-application") replaces HRMS's.
website_redirects = [
	{"source": r"/job_application(/.*)?", "target": "/apply"},
]

after_request = ["bb_academy_hrms.utils.http.after_request"]

# ZKTeco biometric terminals push punches to /iclock/* (ADMS protocol)
page_renderer = ["bb_academy_hrms.integrations.zkteco_push.ZKPushRenderer"]

permission_query_conditions = {
	"Attendance": "bb_academy_hrms.utils.permissions.attendance_query",
	"Employee Checkin": "bb_academy_hrms.utils.permissions.checkin_query",
}

has_permission = {
	"Attendance": "bb_academy_hrms.utils.permissions.private_attendance_has_permission",
	"Employee Checkin": "bb_academy_hrms.utils.permissions.private_attendance_has_permission",
}

doc_events = {
	"Job Applicant": {
		"validate": "bb_academy_hrms.utils.job_applicant.validate",
	},
	"Job Offer": {
		"validate": "bb_academy_hrms.utils.letters.job_offer_validate",
	},
	"Employee": {
		"validate": [
			"bb_academy_hrms.integrations.zkteco_push.employee_validate",
			"bb_academy_hrms.utils.employee_user.employee_validate",
			"bb_academy_hrms.utils.joining_kit.employee_validate",
		],
		"after_insert": [
			"bb_academy_hrms.utils.joining_kit.employee_after_insert",
			"bb_academy_hrms.utils.employee_welcome.employee_after_insert",
		],
		"on_update": "bb_academy_hrms.integrations.zkteco_push.employee_on_update",
	},
	"Employee Checkin": {
		"before_insert": "bb_academy_hrms.utils.checkin_source.before_insert",
		"after_insert": "bb_academy_hrms.utils.penalties.on_checkin_insert",
	},
	"Salary Slip": {
		"before_validate": "bb_academy_hrms.utils.penalties.before_salary_slip_validate",
		"validate": "bb_academy_hrms.utils.penalties.apply_to_salary_slip",
	},
}

scheduler_events = {
	"hourly": ["bb_academy_hrms.integrations.zkteco_push.sync_employees_to_devices"],
	"daily": ["bb_academy_hrms.utils.penalties.daily_mark_absences"],
}

# Tile on the apps screen
add_to_apps_screen = [
	{
		"name": "bb_academy_hrms",
		"logo": "/assets/bb_academy_hrms/bbhr/icons/icon-192.png",
		"title": "BB HR",
		"route": "/bbhr",
		"desk_route": "/desk/bb-hr",
		"has_permission": "bb_academy_hrms.utils.permissions.check_app_permission",
		"sequence_id": 0.2,
	}
]
