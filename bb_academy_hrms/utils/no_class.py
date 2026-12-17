"""No Class: HR has told a teacher there is no class for one of their sessions that day.

A tuition centre sometimes has no students for a slot; HR phones the teacher not to come.
That session is then

  * unpaid: a whole day of No Class drops the day (marked Absent so payroll skips it), and a
    No Class session on a day the teacher works in another session costs 1x that session's
    minutes (the "No Class (Unpaid)" deduction);
  * not penalised: no 2x absence cut and no late / early / missed-session cut for it.

Sessions are the same Morning / Afternoon / Evening split as the rest of BB HR
(api.team.session_of: by the time the shift starts).
"""

from collections import defaultdict

import frappe
from frappe import _
from frappe.utils import getdate

SESSION_KEYS = {"Morning": "morning", "Afternoon": "afternoon", "Evening": "evening"}
SESSION_NAMES = {v: k for k, v in SESSION_KEYS.items()}


def no_class_sessions(employees, from_date, to_date):
	"""{(employee, date): {"morning", ...}} of sessions marked No Class in the range."""
	out = defaultdict(set)
	if not employees:
		return out
	for r in frappe.get_all(
		"BB HR No Class",
		filters={"employee": ["in", list(employees)], "date": ["between", [getdate(from_date), getdate(to_date)]]},
		fields=["employee", "date", "session"],
		ignore_permissions=True,
	):
		if r.session in SESSION_KEYS:
			out[(r.employee, getdate(r.date))].add(SESSION_KEYS[r.session])
	return out


def validate_entry(doc):
	if doc.session not in SESSION_KEYS:
		frappe.throw(_("Pick Morning, Afternoon or Evening."))
	dup = frappe.db.exists(
		"BB HR No Class",
		{"employee": doc.employee, "date": doc.date, "session": doc.session, "name": ["!=", doc.name or ""]},
	)
	if dup:
		frappe.throw(_("{0} is already marked No Class for the {1} session on {2}.").format(doc.employee_name or doc.employee, doc.session.lower(), frappe.format(doc.date, "Date")))
	if not doc.marked_by:
		doc.marked_by = frappe.session.user
