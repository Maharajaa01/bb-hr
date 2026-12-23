"""Session holidays: one session of a day is a holiday, the rest is worked.

E.g. Thaipoosam 2027: full-time staff have the morning off and come in for the evening.
Unlike No Class, the session off is paid and never counted as missed: it is simply not
scheduled that day (BB HR Session Holiday, optionally limited to one Employment Type).
"""

from collections import defaultdict

import frappe
from frappe.utils import getdate

from bb_academy_hrms.utils.no_class import SESSION_KEYS


def session_holidays(employees, from_date, to_date):
	"""{(employee, date): {"morning", ...}} of sessions that are a holiday for each employee."""
	out = defaultdict(set)
	employees = list(employees or [])
	if not employees:
		return out
	entries = frappe.get_all(
		"BB HR Session Holiday",
		filters={"date": ["between", [getdate(from_date), getdate(to_date)]]},
		fields=["date", "session", "employment_type"],
		ignore_permissions=True,
	)
	if not entries:
		return out
	types = dict(
		frappe.get_all(
			"Employee", filters={"name": ["in", employees]}, fields=["name", "employment_type"], as_list=True, ignore_permissions=True
		)
	)
	for h in entries:
		if h.session not in SESSION_KEYS:
			continue
		for emp in employees:
			if not h.employment_type or types.get(emp) == h.employment_type:
				out[(emp, getdate(h.date))].add(SESSION_KEYS[h.session])
	return out


def notes(from_date, to_date):
	"""{date: [{"session", "description", "employment_type"}]} for showing on calendars."""
	out = defaultdict(list)
	for h in frappe.get_all(
		"BB HR Session Holiday",
		filters={"date": ["between", [getdate(from_date), getdate(to_date)]]},
		fields=["date", "session", "description", "employment_type"],
		order_by="date asc",
		ignore_permissions=True,
	):
		out[getdate(h.date)].append({"session": h.session, "description": h.description, "employment_type": h.employment_type})
	return out
