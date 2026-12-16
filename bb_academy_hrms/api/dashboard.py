"""The employee home screen in one round trip."""

from datetime import timedelta

import frappe
from frappe.utils import get_datetime, get_first_day, get_last_day, getdate, now_datetime, today

from bb_academy_hrms.api import attendance, holidays, salary
from bb_academy_hrms.api.history import summarize
from bb_academy_hrms.utils import permissions as perm


def month_summary(employee, ref=None):
	ref = getdate(ref or today())
	start, end = get_first_day(ref), get_last_day(ref)
	rows = frappe.get_all(
		"Attendance",
		filters={"employee": employee, "docstatus": 1, "attendance_date": ["between", [start, end]]},
		fields=["attendance_date", "status", "working_hours", "late_entry"],
		ignore_permissions=True,
	)
	upto = min(end, ref)
	hols = holidays.holidays_between(employee, start, upto)
	working_days = (upto - start).days + 1 - len(hols)
	return dict(
		summarize(rows),
		month=start.strftime("%B %Y"),
		working_days_so_far=max(working_days, 0),
		holidays_so_far=len(hols),
		breakdown=month_breakdown(employee, start, upto, rows),
	)


def month_breakdown(employee, start, upto, rows):
	"""This month's absences, late arrivals, early exits and time away in between, each split by
	whether an approved permission covered it.

	Absent: "Absent" days plus "On Leave" days; with permission when it was approved leave.
	Late / early / in between: one count per occurrence (a split shift can have several a day),
	measured from the punches against the shift sessions with the shift's grace periods, the same
	way payroll measures them. With permission when an approved permission covers all of it."""
	from bb_academy_hrms.utils import penalties as pen

	out = {k: {"count": 0, "with_permission": 0, "without_permission": 0, "minutes": 0} for k in ("absent", "late", "early", "between")}
	permits = pen.approved_permissions([employee], start, upto)
	att = {getdate(r.attendance_date): r.status for r in rows}

	for d, status in att.items():
		if d > upto or status not in ("Absent", "On Leave"):
			continue
		ok = status == "On Leave" or permits.get((employee, d), {}).get("leave") is not None
		_tally(out["absent"], ok)

	emps = pen._employees([employee])
	if not emps:
		return out
	shifts_on = pen.shift_lookup(emps)
	holidays = pen._holidays(emps, start, upto).get(employee, {})
	logs = pen._logs([employee], start, upto).get(employee, [])
	now = now_datetime()
	d = start
	while d <= upto:
		day, d = d, d + timedelta(days=1)
		if day in holidays or att.get(day) in ("Absent", "On Leave", "Half Day") or not pen._in_service(emps[0], day):
			continue
		segs = pen.day_segments(shifts_on(employee, day))
		day_start = get_datetime(f"{day} 00:00:00")
		todays = pen._day_logs(logs, day_start, segs)
		if not todays:
			continue
		# any approved permission counts here, informed beforehand or not
		times = [(a, b, True) for a, b, _informed in permits.get((employee, day), {"times": []})["times"]]
		result = pen.analyze_day(segs, pen.worked_spans(todays, day_start, segs), times)
		now_min = (now - day_start).total_seconds() / 60
		for g in result.gaps:
			if g.kind in out and g.end <= now_min:  # today: only time already gone by
				_tally(out[g.kind], not g.unpermitted, g.minutes)
	return out


def _tally(bucket, permitted, minutes=0):
	bucket["count"] += 1
	bucket["with_permission" if permitted else "without_permission"] += 1
	bucket["minutes"] += minutes


@frappe.whitelist(methods=["GET"])
def get_dashboard():
	emp = perm.require_employee()
	return {
		"today": attendance.get_status(),
		"month": month_summary(emp.name),
		"upcoming_holidays": holidays.upcoming(emp.name, limit=4),
		"recent_slips": salary.recent_slips(emp.name, limit=3),
	}
