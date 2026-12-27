"""Who is asking, and which employees may they see?

Every BB HR endpoint resolves scope here, server side. The UI hides what a
user cannot open, but the checks in this module are what actually enforce it.

Scopes
  * Employee          - their own records only.
  * Approver          - employee whose designation is in APPROVER_DESIGNATIONS
                        (MD, Senior Manager, Manager): every employee's
                        attendance and leave / permission approvals. Never salary.
  * HR administrator  - HR Manager, HR User or System Manager: every employee's
                        attendance. Not other people's salary slips.

Salary slips in this app: every employee sees their own. Only the Managing
Director (SALARY_DESIGNATIONS), and the Administrator account, see anyone else's.
The Desk keeps its standard role permissions, so HR Manager / HR User still
create and submit slips (payroll) there.

Employee `reports_to` grants nothing: BB Academy does not maintain it, and only
HR and the approver designations decide requests.

Private employees (designation in PRIVATE_DESIGNATIONS, i.e. the Managing Director)
are left out of everyone's attendance views except their own and those of
Administrator / System Manager. `hidden_employees` lists them for a viewer.
"""

import frappe
from frappe import _

HR_ROLES = ("HR Manager", "HR User", "System Manager")
PRIVATE_DESIGNATIONS = ("Managing Director",)
SEES_PRIVATE_ROLES = ("System Manager",)
# Besides HR, only these designations approve requests and see the team views.
APPROVER_DESIGNATIONS = ("Managing Director", "Senior Manager", "Manager")
# The only designations that may see other employees' salary slips.
SALARY_DESIGNATIONS = ("Managing Director",)


def is_hr(user=None):
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return bool(set(frappe.get_roles(user)) & set(HR_ROLES))


def get_employee_for_user(user=None):
	"""The Employee record linked to this user, or None. Active employees win over others."""
	user = user or frappe.session.user
	if not user or user == "Guest":
		return None
	rows = frappe.get_all(
		"Employee",
		filters={"user_id": user, "status": ["!=", "Left"]},
		fields=[
			"name",
			"employee_name",
			"first_name",
			"designation",
			"department",
			"company",
			"image",
			"status",
			"holiday_list",
			"default_shift",
			"date_of_joining",
			"reports_to",
			"lft",
			"rgt",
		],
		order_by="creation asc",
		ignore_permissions=True,
	)
	active = [r for r in rows if r.status == "Active"]
	return (active or rows or [None])[0]


def require_employee(user=None):
	emp = get_employee_for_user(user)
	if not emp:
		frappe.throw(
			_(
				"Your login is not linked to an employee record. Ask HR to set your user on your Employee profile."
			),
			title=_("No Employee Record"),
			exc=frappe.PermissionError,
		)
	if emp.status != "Active":
		frappe.throw(
			_("Your employee record is {0}. Only active employees can use this.").format(emp.status),
			title=_("Inactive Employee"),
			exc=frappe.PermissionError,
		)
	return emp


def is_approver_employee(emp):
	"""An active employee whose designation makes them an approver for everyone."""
	designation = ((emp and emp.designation) or "").strip().lower()
	return bool(
		emp and emp.status == "Active" and designation in {d.lower() for d in APPROVER_DESIGNATIONS}
	)


def is_manager(user=None):
	return is_approver_employee(get_employee_for_user(user))


def _everyone_but(own, hidden):
	return frappe.get_all(
		"Employee",
		filters={"status": "Active", "name": ["not in", [own, *hidden]]},
		pluck="name",
		order_by="employee_name asc",
		ignore_permissions=True,
	)


def hidden_employees(user=None, own=None):
	"""Employee ids whose attendance this user may not see (never their own record)."""
	user = user or frappe.session.user
	if user == "Administrator" or set(frappe.get_roles(user)) & set(SEES_PRIVATE_ROLES):
		return []
	if own is None:
		emp = get_employee_for_user(user)
		own = emp.name if emp else None
	return [
		e
		for e in frappe.get_all(
			"Employee",
			filters={"designation": ["in", PRIVATE_DESIGNATIONS]},
			pluck="name",
			ignore_permissions=True,
		)
		if e != own
	]


def scope(user=None):
	"""Describe what this user may see. `employees` is None for HR (meaning: everyone)."""
	user = user or frappe.session.user
	emp = get_employee_for_user(user)
	hr = is_hr(user)
	hidden = hidden_employees(user, own=emp.name if emp else "")
	approver = is_approver_employee(emp)
	subordinates = _everyone_but(emp.name, hidden) if approver and not hr else []
	return frappe._dict(
		user=user,
		employee=emp,
		is_hr=hr,
		is_manager=approver,
		subordinates=subordinates,
		employees=None if hr else ([emp.name] if emp else []) + subordinates,
		hidden=hidden,
	)


def visible_employees(user=None):
	"""List of employee ids this user may view, or None meaning 'all' (HR)."""
	return scope(user).employees


def assert_can_view(employee, user=None, salary=False):
	"""Throw PermissionError unless `user` may see `employee`'s records.

	Salary data is stricter: only the employee themself or the Managing Director.
	"""
	if not employee or not frappe.db.exists("Employee", employee):
		frappe.throw(_("Employee not found."), frappe.DoesNotExistError)
	s = scope(user)
	own = s.employee and s.employee.name == employee
	if salary:
		# never widened by HR roles or approver designations
		if own or can_view_all_salaries(user):
			return s
		frappe.throw(_("You are not allowed to view this employee's salary."), frappe.PermissionError)
	if employee in s.hidden:
		frappe.throw(_("You are not allowed to view this employee's records."), frappe.PermissionError)
	if s.is_hr or own or employee in s.subordinates:
		return s
	frappe.throw(_("You are not allowed to view this employee's records."), frappe.PermissionError)


def can_view_all_salaries(user=None):
	"""Managing Director (active) or the Administrator account. Not HR roles."""
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	emp = get_employee_for_user(user)
	designation = ((emp and emp.designation) or "").strip().lower()
	return bool(
		emp and emp.status == "Active" and designation in {d.lower() for d in SALARY_DESIGNATIONS}
	)


def require_hr(user=None):
	if not is_hr(user):
		frappe.throw(_("Only HR can do this."), frappe.PermissionError)


def require_team_access(user=None):
	"""Managers and HR only. Returns the scope."""
	s = scope(user)
	if not (s.is_hr or s.subordinates):
		frappe.throw(_("This view is for HR and management."), frappe.PermissionError)
	return s


# Desk: keep private employees' Attendance and Employee Checkin out of lists,
# reports built on them and direct links, for everyone who may not see them.
def private_attendance_query(user=None, doctype=None):
	hidden = hidden_employees(user)
	if not hidden:
		return ""
	table = f"`tab{doctype or 'Attendance'}`"
	return f"{table}.employee not in ({', '.join(frappe.db.escape(e) for e in hidden)})"


def attendance_query(user=None, doctype=None):
	return private_attendance_query(user, "Attendance")


def checkin_query(user=None, doctype=None):
	return private_attendance_query(user, "Employee Checkin")


def private_attendance_has_permission(doc, ptype=None, user=None, debug=False):
	if doc.get("employee") and doc.employee in hidden_employees(user):
		return False
	return True


def check_app_permission():
	"""Shows the BB HR tile on the apps screen only to HR and linked employees."""
	user = frappe.session.user
	if user == "Guest":
		return False
	return bool({"HR User", "HR Manager", "System Manager"} & set(frappe.get_roles())) or bool(
		get_employee_for_user(user)
	)
