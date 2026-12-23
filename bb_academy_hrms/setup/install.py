"""Install / migrate hooks: custom fields on Employee Checkin and default settings."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from bb_academy_hrms.setup import recruitment

CHECKIN_FIELDS = {
	"Employee Checkin": [
		{
			"fieldname": "bbhr_source",
			"fieldtype": "Select",
			"label": "Check-in Source",
			"options": "\nMobile\nBiometric\nManual",
			"description": "Mobile: BB HR app. Biometric: attendance machine. Manual: added by HR.",
			"insert_after": "log_type",
			"read_only": 1,
			"no_copy": 1,
			"in_list_view": 1,
			"in_standard_filter": 1,
		},
		{
			"fieldname": "bbhr_section",
			"fieldtype": "Section Break",
			"label": "BB HR",
			"insert_after": "shift_actual_end",
			"collapsible": 1,
		},
		{
			"fieldname": "bbhr_office_location",
			"fieldtype": "Data",
			"label": "Office Location",
			"insert_after": "bbhr_section",
			"read_only": 1,
		},
		{
			"fieldname": "bbhr_distance",
			"fieldtype": "Float",
			"label": "Distance From Office (m)",
			"insert_after": "bbhr_office_location",
			"read_only": 1,
			"precision": "1",
		},
		{
			"fieldname": "bbhr_accuracy",
			"fieldtype": "Float",
			"label": "GPS Accuracy (m)",
			"insert_after": "bbhr_distance",
			"read_only": 1,
			"precision": "1",
		},
		{
			"fieldname": "bbhr_column_break",
			"fieldtype": "Column Break",
			"insert_after": "bbhr_accuracy",
		},
		{
			"fieldname": "bbhr_photo",
			"fieldtype": "Attach Image",
			"label": "Check-in Photo",
			"insert_after": "bbhr_column_break",
			"read_only": 1,
		},
		{
			"fieldname": "bbhr_request_id",
			"fieldtype": "Data",
			"label": "Request ID",
			"insert_after": "bbhr_photo",
			"read_only": 1,
			"unique": 1,
			"no_copy": 1,
			"hidden": 1,
		},
		{
			"fieldname": "bbhr_face_status",
			"fieldtype": "Select",
			"label": "Face Check",
			"options": "\nVerified\nEnrolled",
			"insert_after": "bbhr_request_id",
			"read_only": 1,
			"no_copy": 1,
		},
		{
			"fieldname": "bbhr_face_score",
			"fieldtype": "Float",
			"label": "Face Match Score",
			"insert_after": "bbhr_face_status",
			"read_only": 1,
			"precision": "3",
			"no_copy": 1,
		},
	]
}

PAYROLL_FIELDS = {
	"Attendance": [
		{
			"fieldname": "bbhr_auto_absent",
			"fieldtype": "Check",
			"label": "Marked Absent by BB HR",
			"description": "No check-in during the shift. Cancelled automatically if a punch for the day arrives later.",
			"insert_after": "status",
			"read_only": 1,
			"no_copy": 1,
		}
	],
	"Salary Slip": [
		{
			"fieldname": "bbhr_penalty_section",
			"fieldtype": "Section Break",
			"label": "Permission Deductions",
			"insert_after": "deductions",
			"collapsible": 1,
		},
		{
			"fieldname": "bbhr_absent_days",
			"fieldtype": "Float",
			"label": "Absent Days Without Permission",
			"description": "Each costs one extra day's pay on top of the lost payment day (2x in all).",
			"insert_after": "bbhr_penalty_section",
			"read_only": 1,
			"precision": "1",
			"no_copy": 1,
		},
		{
			"fieldname": "bbhr_permitted_minutes",
			"fieldtype": "Int",
			"label": "Minutes Missed With Permission (1x)",
			"insert_after": "bbhr_absent_days",
			"read_only": 1,
			"no_copy": 1,
		},
		{
			"fieldname": "bbhr_unpermitted_minutes",
			"fieldtype": "Int",
			"label": "Minutes Missed Without Permission (2x)",
			"insert_after": "bbhr_permitted_minutes",
			"read_only": 1,
			"no_copy": 1,
		},
		{
			"fieldname": "bbhr_penalty_details",
			"fieldtype": "Long Text",
			"label": "Permission Deduction Details",
			"insert_after": "bbhr_unpermitted_minutes",
			"read_only": 1,
			"hidden": 1,
			"no_copy": 1,
		},
	],
}

# The company org chart, kept apart from reports_to (which BB Academy does not maintain).
HIERARCHY_FIELDS = {
	"Employee": [
		{
			"fieldname": "bbhr_hierarchy_parent",
			"fieldtype": "Link",
			"options": "Employee",
			"label": "Hierarchy Parent",
			"description": "Who this employee sits under on the Company Hierarchy chart in BB HRMS.",
			"insert_after": "branch",
		},
		{
			"fieldname": "bbhr_hierarchy_title",
			"fieldtype": "Data",
			"label": "Hierarchy Title",
			"description": "Role shown on the chart, e.g. Teaching Incharge 1. Blank uses the designation.",
			"insert_after": "bbhr_hierarchy_parent",
		},
		{
			"fieldname": "bbhr_hierarchy_group",
			"fieldtype": "Data",
			"label": "Hierarchy Group",
			"description": "Optional box on the chart, e.g. Subject Staffs. Same parent + same group are shown together.",
			"insert_after": "bbhr_hierarchy_title",
		},
		{
			"fieldname": "bbhr_hierarchy_order",
			"fieldtype": "Int",
			"label": "Hierarchy Order",
			"description": "Position on the chart; lower numbers come first.",
			"insert_after": "bbhr_hierarchy_group",
		},
	],
}


# A new year's Holiday List names the list it carries on from, so BB HR reads the pair as one
# calendar: December stays right after staff move to the new list, January before they do.
HOLIDAY_FIELDS = {
	"Holiday List": [
		{
			"fieldname": "bbhr_continues_from",
			"fieldtype": "Link",
			"options": "Holiday List",
			"label": "Continues From",
			"description": "Last year's list for the same staff (e.g. BB Academy 2026 for BB Academy 2027). BB HR reads them together.",
			"insert_after": "to_date",
		}
	],
}


def after_install():
	after_migrate()


def after_migrate():
	create_custom_fields(CHECKIN_FIELDS, update=True)
	create_custom_fields(PAYROLL_FIELDS, update=True)
	create_custom_fields(HIERARCHY_FIELDS, update=True)
	create_custom_fields(HOLIDAY_FIELDS, update=True)
	recruitment.setup()
	setup_payroll_components()
	tidy_workspaces()
	require_employee_email()
	hide_employee_fields()
	fetch_face_models()


def tidy_workspaces():
	"""Drop the old "My HR" workspace and hide "Home" from the Desk sidebar.

	Runs on every migrate because Home is a standard workspace that an update
	of its own app could re-sync visible again.
	"""
	if frappe.db.exists("Workspace", "My HR"):
		frappe.delete_doc("Workspace", "My HR", force=True, ignore_permissions=True)
	if frappe.db.exists("Workspace", "Home"):
		frappe.db.set_value("Workspace", "Home", "is_hidden", 1, update_modified=False)
	separate_recruitment_and_payroll()


# Sidebar order right after "BB HR" (0.5).
RECRUITMENT_SEQUENCE = 0.6
PAYROLL_SEQUENCE = 0.7
WORKSPACE_CHILD_TABLES = ("links", "shortcuts", "charts", "number_cards", "quick_lists", "custom_blocks")


def separate_recruitment_and_payroll():
	"""Show Recruitment and Payroll as their own top-level Desk workspaces.

	HRMS v15 ships them only as children of "HR" and "Payroll" parent pages
	that this site does not have, so they never reach the sidebar. Recruitment
	is lifted to the top level; a top-level "Payroll" is built from HRMS's
	"Salary Payout" page (which it replaces), with "Tax & Benefits" under it.
	Runs on every migrate because an HRMS update re-syncs its workspaces.
	"""
	recruitment.build_workspace()
	if frappe.db.exists("Workspace", "Recruitment"):
		frappe.db.set_value("Workspace", "Recruitment", "sequence_id", RECRUITMENT_SEQUENCE, update_modified=False)

	if not frappe.db.exists("Workspace", "Payroll") and frappe.db.exists("Workspace", "Salary Payout"):
		source = frappe.get_doc("Workspace", "Salary Payout")
		payroll = frappe.new_doc("Workspace")
		payroll.update(
			{
				"name": "Payroll",
				"label": "Payroll",
				"title": "Payroll",
				"module": "BB_Academy_HRMS",
				"public": 1,
				"icon": source.icon or "income",
				"indicator_color": source.indicator_color,
				"content": source.content,
			}
		)
		for table in WORKSPACE_CHILD_TABLES:
			for row in source.get(table) or []:
				payroll.append(table, row.as_dict(no_default_fields=True))
		for role in source.get("roles") or []:
			payroll.append("roles", {"role": role.role})
		# No JSON export into this app in developer mode: the page lives in the DB.
		in_patch = frappe.flags.in_patch
		frappe.flags.in_patch = True
		try:
			payroll.insert(ignore_permissions=True)
		finally:
			frappe.flags.in_patch = in_patch

	if frappe.db.exists("Workspace", "Payroll"):
		frappe.db.set_value(
			"Workspace",
			"Payroll",
			{"parent_page": "", "is_hidden": 0, "sequence_id": PAYROLL_SEQUENCE},
			update_modified=False,
		)
		if frappe.db.exists("Workspace", "Salary Payout"):  # its content is the Payroll page now
			frappe.db.set_value("Workspace", "Salary Payout", "is_hidden", 1, update_modified=False)
		if frappe.db.exists("Workspace", "Tax & Benefits"):
			frappe.db.set_value(
				"Workspace", "Tax & Benefits", {"parent_page": "Payroll", "is_hidden": 0}, update_modified=False
			)

	frappe.cache.delete_key("bootinfo")


def require_employee_email():
	"""Company Email is mandatory on a new Employee (it becomes the login user).

	Only new records show it as required, so existing employees without one can
	still be edited; the server-side check is in utils/employee_user.py.
	"""
	from frappe.custom.doctype.property_setter.property_setter import make_property_setter

	for prop, value, ptype in (
		("mandatory_depends_on", "eval:doc.__islocal", "Code"),
		("allow_in_quick_entry", "1", "Check"),
	):
		make_property_setter("Employee", "company_email", prop, value, ptype, validate_fields_for_doctype=False)


# Employee form fields/sections this academy does not use. A hidden section hides its fields too.
HIDDEN_EMPLOYEE_FIELDS = (
	"approvers_section",  # Attendance & Leaves > Approvers (only HR Manager approves)
	"contract_end_date",
	"payroll_cost_center",
	"provident_fund_account",
	"micr_code",
	"iban",
	"health_insurance_section",
	"passport_details_section",
)


def hide_employee_fields():
	"""Hide unused Employee fields on the Desk form (property setters, so ERPNext/HRMS updates keep them hidden)."""
	from frappe.custom.doctype.property_setter.property_setter import make_property_setter

	meta = frappe.get_meta("Employee")
	for fieldname in HIDDEN_EMPLOYEE_FIELDS:
		if not meta.has_field(fieldname):
			continue
		make_property_setter("Employee", fieldname, "hidden", 1, "Check", validate_fields_for_doctype=False)
	frappe.clear_cache(doctype="Employee")


def setup_payroll_components():
	"""Deduction components for the permission rules; best effort so migrate never fails on accounts."""
	from bb_academy_hrms.utils import penalties

	try:
		penalties.ensure_components()
	except Exception as e:
		frappe.log_error(title="BB HR: could not set up permission salary components")
		print(f"BB HR: salary components not set up ({e}).")


def fetch_face_models():
	"""Best effort: a failed download must not break migrate; the first face scan retries it."""
	from bb_academy_hrms.utils import face

	try:
		face.download_models()
	except Exception as e:
		print(f"BB HR: could not download face models now ({e}); they will be fetched on first use.")


def sync():
	"""Install only this app's schema on a live site without a full `bench migrate`:

	bench --site <site> execute bb_academy_hrms.setup.install.sync
	"""
	for name in ("bb_hr_kit_setting", "bb_hr_kit_item", "bb_hr_demo_panel", "bb_hr_office_location", "bb_hr_settings", "bb_hr_face_profile", "bb_hr_permission_request", "bb_hr_no_class", "bb_hr_session_holiday"):
		frappe.reload_doc("bb_academy_hrms", "doctype", name, force=True)
	after_migrate()
	frappe.db.commit()
	print("BB HR schema synced.")
