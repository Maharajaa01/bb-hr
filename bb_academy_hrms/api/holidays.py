"""Holiday calendar from the employee's assigned Holiday List (falls back to the company default)."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate, today

from bb_academy_hrms.utils import permissions as perm


def holiday_list_for(employee):
	from erpnext.setup.doctype.employee.employee import get_holiday_list_for_employee

	return get_holiday_list_for_employee(employee, raise_exception=False)


def linked_lists(holiday_list):
	"""The list with every year it is linked to through "Continues From" (both directions).

	Each list holds only its own year, so their holidays together are one calendar: an employee
	still on the 2026 list sees 2027's holidays in January, and one moved to 2027 keeps December."""
	if not holiday_list:
		return []
	links = dict(frappe.get_all("Holiday List", fields=["name", "bbhr_continues_from"], as_list=True, ignore_permissions=True)) if frappe.get_meta("Holiday List").has_field("bbhr_continues_from") else {}
	chain, todo = {holiday_list}, [holiday_list]
	while todo:
		hl = todo.pop()
		near = {links.get(hl)} | {n for n, prev in links.items() if prev == hl}
		for n in near - chain - {None}:
			chain.add(n)
			todo.append(n)
	return sorted(chain)


def holidays_between(employee, from_date, to_date, holiday_list=None):
	holiday_list = holiday_list or holiday_list_for(employee)
	if not holiday_list:
		return []
	return frappe.get_all(
		"Holiday",
		filters={"parent": ["in", linked_lists(holiday_list)], "holiday_date": ["between", [getdate(from_date), getdate(to_date)]]},
		fields=["holiday_date", "description", "weekly_off"],
		order_by="holiday_date asc",
		ignore_permissions=True,
	)


def holiday_on(employee, date):
	rows = holidays_between(employee, date, date)
	if not rows:
		return None
	return {
		"date": str(rows[0].holiday_date),
		"description": _clean(rows[0].description),
		"weekly_off": cint(rows[0].weekly_off),
	}


def upcoming(employee, limit=5, include_weekly_off=False):
	start = getdate(today())
	rows = holidays_between(employee, start, add_days(start, 366))
	if not include_weekly_off:
		rows = [r for r in rows if not r.weekly_off]
	return [_row(r) for r in rows[:limit]]


def session_holidays_for(employee, from_date, to_date):
	"""[{date, description, session}] of the employee's session holidays in the range."""
	from bb_academy_hrms.utils.session_holiday import notes

	etype = frappe.db.get_value("Employee", employee, "employment_type")
	return [
		{"date": str(d), "description": _clean(n["description"]), "session": n["session"]}
		for d, entries in notes(from_date, to_date).items()
		for n in entries
		if not n["employment_type"] or n["employment_type"] == etype
	]


def _clean(text):
	return frappe.utils.strip_html(text or "").strip()


def _row(r):
	return {
		"date": str(r.holiday_date),
		"description": _clean(r.description),
		"weekly_off": cint(r.weekly_off),
	}


@frappe.whitelist(methods=["GET"])
def get_holidays(year=None, employee=None):
	"""All holidays for a calendar year. `employee` defaults to the caller; others need scope."""
	if employee:
		perm.assert_can_view(employee)
	else:
		employee = perm.require_employee().name
	year = cint(year) or getdate(today()).year
	if year < 2000 or year > 2100:
		frappe.throw(_("Invalid year."))
	holiday_list = holiday_list_for(employee)
	rows = holidays_between(employee, f"{year}-01-01", f"{year}-12-31", holiday_list)
	return {
		# one session off, the rest worked (e.g. morning off on Thaipoosam for full-time staff)
		"session_holidays": session_holidays_for(employee, f"{year}-01-01", f"{year}-12-31"),
		"employee": employee,
		"employee_name": frappe.db.get_value("Employee", employee, "employee_name"),
		"holiday_list": holiday_list,
		"year": year,
		"holidays": [_row(r) for r in rows],
		"upcoming": upcoming(employee, limit=5),
	}
