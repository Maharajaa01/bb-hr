"""Welcome email for a new Employee: login ID, set-password link and the staff web app links.

Runs as the Employee `after_insert` doc event and replaces Frappe's generic
"Complete Registration" mail, which employee_user.py suppresses. The mail is queued in
the same transaction, so nothing goes out if the Employee fails to save.
"""

import frappe
from frappe import _
from frappe.utils import cint, get_url
from frappe.utils.password import has_password

# (app, label, route, what it is for); apps not installed on the site are left out.
STAFF_APPS = [
	("bb_academy_hrms", "BB HR", "/bbhr", "Attendance, leave, permissions and salary slips"),
	("bb_performance_manager", "BB Performance Manager", "/performance", "Your tasks and performance"),
	("bbhelp_desk", "BB Help Desk", "/bbhelp", "Raise and follow up issues"),
]


def employee_after_insert(doc, method=None):
	if not doc.user_id or doc.status != "Active":
		return

	# A mail problem must not stop HR from creating the employee.
	frappe.db.savepoint("bbhr_welcome")
	try:
		sent_to = send_welcome_email(doc)
	except Exception as e:
		frappe.db.rollback(save_point="bbhr_welcome")
		if isinstance(e, frappe.OutgoingEmailError):
			frappe.clear_last_message()
		frappe.log_error(title="BB HR: employee welcome email failed")
		frappe.msgprint(
			_("Employee created, but the welcome email could not be sent. See the Error Log."),
			indicator="orange",
			alert=True,
		)
		return

	if sent_to:
		frappe.msgprint(_("Welcome email queued for {0}").format(sent_to), indicator="green", alert=True)


def send_welcome_email(employee):
	"""Queue the welcome email; returns the address, or None if the login is disabled."""
	user = frappe.get_doc("User", employee.user_id)
	if not user.enabled:
		return None

	# Someone who already has a password keeps it: only a new login gets a set-password link.
	link = None if has_password(user.name) else user._reset_password()

	frappe.sendmail(
		recipients=[user.email],
		subject=_("Welcome to BB Academy: your login details"),
		template="employee_welcome",
		args={
			"employee_name": employee.employee_name,
			"login_id": user.name,
			"set_password_url": link,
			"link_validity": _link_validity(),
			"login_url": _url("/login"),
			"forgot_url": _url("/login#forgot"),
			"apps": staff_apps(),
		},
		reference_doctype="Employee",
		reference_name=employee.name,
		retry=3,
		redact_message_after_send=True,  # it carries a password link
	)
	return user.email


def staff_apps():
	installed = frappe.get_installed_apps()
	return [
		{"label": label, "url": _url(route), "description": _(description)}
		for app, label, route, description in STAFF_APPS
		if app in installed
	]


def _url(path):
	return get_url(path, allow_header_override=False)


def _link_validity():
	"""System Settings' reset link expiry in words, e.g. "20 minutes"; empty if links never expire."""
	minutes = cint(frappe.get_system_settings("reset_password_link_expiry_duration")) // 60
	if not minutes:
		return ""
	if minutes % 1440 == 0:
		days = minutes // 1440
		return _("1 day") if days == 1 else _("{0} days").format(days)
	if minutes % 60 == 0:
		hours = minutes // 60
		return _("1 hour") if hours == 1 else _("{0} hours").format(hours)
	return _("1 minute") if minutes == 1 else _("{0} minutes").format(minutes)
