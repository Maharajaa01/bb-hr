"""Staff holidays for 2027, from management's "Holidays Schedule - Academic Year 2027".

Creates one 2027 Holiday List per working pattern (same patterns as the 2026 lists in
payroll_setup.py) and the full-time "morning off, evening working" days as
BB HR Session Holidays. Part-time and full-time staff share the same full-day holidays.

Idempotent:

    bench --site <site> execute bb_academy_hrms.setup.holidays_2027.execute

Each 2027 list "Continues From" its 2026 list, so BB HR reads them as one calendar whichever
one an employee is on. Employees are NOT moved here: once December 2026 payroll is done
(HRMS payroll reads only the employee's own list), run

    bench --site <site> execute bb_academy_hrms.setup.holidays_2027.switch_employees --kwargs "{'dry_run': False}"
"""

from datetime import date, timedelta

import frappe

YEAR_START, YEAR_END = date(2027, 1, 1), date(2027, 12, 31)

# 2026 list -> (2027 list, weekdays that are WORKING days; None = every day works)
LISTS = {
	"BB Academy 2026": ("BB Academy 2027", {0, 1, 2, 3, 4, 5}),
	"BBA 2026 - No Weekly Off": ("BBA 2027 - No Weekly Off", None),
	"BBA 2026 - Sunday Only Staff": ("BBA 2027 - Sunday Only Staff", {6}),
	"BBA 2026 - Saturday Only Staff": ("BBA 2027 - Saturday Only Staff", {5}),
	"BBA 2026 - Monday & Tuesday Staff": ("BBA 2027 - Monday & Tuesday Staff", {0, 1}),
}

# full-day "Leave" for both part-time and full-time staff
HOLIDAYS = [
	(date(2027, 1, 1), "New Year"),
	(date(2027, 1, 14), "Pongal"),
	(date(2027, 1, 15), "Pongal"),
	(date(2027, 1, 16), "Pongal"),
	(date(2027, 1, 17), "Pongal"),
	(date(2027, 1, 26), "Republic Day"),
	(date(2027, 4, 14), "Tamil New Year"),
	(date(2027, 8, 15), "Independence Day / Milad-un-Nabi"),
	(date(2027, 9, 4), "Vinayakar Chathurthi"),
	(date(2027, 10, 2), "Gandhi Jayanthi"),
	(date(2027, 10, 8), "Ayudha Pooja"),
	(date(2027, 10, 28), "Deepavali"),
	(date(2027, 10, 29), "Deepavali"),
	(date(2027, 12, 25), "Christmas"),
]

# full-time staff: morning leave, evening working (part-time staff work these days in full)
MORNING_OFF_FULL_TIME = [
	(date(2027, 1, 22), "Thaipoosam"),
	(date(2027, 8, 25), "Krishna Jayanthi"),
	(date(2027, 10, 9), "Vijaya Dasami"),
	(date(2027, 12, 11), "Karthigai Deepam"),
]
FULL_TIME = "Full-time"


def execute():
	setup_holiday_lists()
	setup_session_holidays()
	frappe.db.commit()


def setup_holiday_lists():
	public = dict(HOLIDAYS)
	for old, (name, working) in LISTS.items():
		rows, day = [], YEAR_START
		while day <= YEAR_END:
			if day in public:
				rows.append({"holiday_date": day, "description": public[day], "weekly_off": 0})
			elif working is not None and day.weekday() not in working:
				rows.append({"holiday_date": day, "description": day.strftime("%A"), "weekly_off": 1})
			day += timedelta(days=1)
		doc = frappe.get_doc("Holiday List", name) if frappe.db.exists("Holiday List", name) else frappe.new_doc("Holiday List")
		doc.holiday_list_name = name
		doc.from_date, doc.to_date = YEAR_START, YEAR_END
		doc.bbhr_continues_from = old
		doc.set("holidays", rows)
		doc.save()


def setup_session_holidays():
	for d, description in MORNING_OFF_FULL_TIME:
		existing = frappe.db.get_value("BB HR Session Holiday", {"date": d, "session": "Morning", "employment_type": FULL_TIME})
		doc = frappe.get_doc("BB HR Session Holiday", existing) if existing else frappe.new_doc("BB HR Session Holiday")
		doc.update({"date": d, "session": "Morning", "employment_type": FULL_TIME, "description": description})
		doc.save()


def switch_employees(dry_run=True):
	"""Move every employee (and the company default) from a 2026 list to its 2027 one, after December payroll."""
	moves = []
	for old, (new, _) in LISTS.items():
		for emp in frappe.get_all("Employee", filters={"holiday_list": old}, pluck="name"):
			moves.append((emp, old, new))
			if not dry_run:
				frappe.db.set_value("Employee", emp, "holiday_list", new)
		for company in frappe.get_all("Company", filters={"default_holiday_list": old}, pluck="name"):
			moves.append((company, old, new))
			if not dry_run:
				frappe.db.set_value("Company", company, "default_holiday_list", new)
	if not dry_run:
		frappe.db.commit()
	return moves
