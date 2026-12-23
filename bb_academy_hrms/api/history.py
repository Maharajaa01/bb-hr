"""Attendance history for one employee (self, or someone in the caller's scope)."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, date_diff, flt, get_datetime, get_first_day, getdate, now_datetime, today

from bb_academy_hrms.api.shifts import _shift_types, employee_shifts, hhmm, work_days
from bb_academy_hrms.utils import permissions as perm

STATUSES = ("Present", "Absent", "Half Day", "On Leave", "Work From Home")
MAX_RANGE_DAYS = 400
GAP_KINDS = ("late", "early", "between")


def parse_range(from_date=None, to_date=None, max_days=MAX_RANGE_DAYS):
	to_date = getdate(to_date or today())
	from_date = getdate(from_date or get_first_day(to_date))
	if from_date > to_date:
		frappe.throw(_("From date must be before to date."))
	if date_diff(to_date, from_date) > max_days:
		frappe.throw(_("Pick a range of at most {0} days.").format(max_days))
	return from_date, to_date


def summarize(rows):
	counts = {s: 0 for s in STATUSES}
	for r in rows:
		if r.status in counts:
			counts[r.status] += 1
	return {
		"present": counts["Present"] + counts["Work From Home"],
		"absent": counts["Absent"],
		"half_day": counts["Half Day"],
		"on_leave": counts["On Leave"],
		"late": sum(1 for r in rows if r.get("late_entry")),
		"total_hours": round(sum(flt(r.working_hours) for r in rows), 2),
		"marked": len(rows),
	}


@frappe.whitelist(methods=["GET"])
def get_attendance_history(employee=None, from_date=None, to_date=None, status=None, page=1, page_length=20):
	if employee:
		perm.assert_can_view(employee)
	else:
		employee = perm.require_employee().name
	from_date, to_date = parse_range(from_date, to_date)
	if status and status not in STATUSES:
		frappe.throw(_("Unknown status."))

	base = {"employee": employee, "docstatus": 1, "attendance_date": ["between", [from_date, to_date]]}
	filters = dict(base, **({"status": status} if status else {}))
	page, page_length = max(cint(page), 1), min(max(cint(page_length), 1), 100)

	fields = [
		"name",
		"attendance_date",
		"status",
		"working_hours",
		"in_time",
		"out_time",
		"late_entry",
		"early_exit",
		"leave_type",
		"shift",
	]
	rows = frappe.get_all(
		"Attendance",
		filters=filters,
		fields=fields,
		order_by="attendance_date desc",
		start=(page - 1) * page_length,
		page_length=page_length,
		ignore_permissions=True,
	)
	all_rows = frappe.get_all(
		"Attendance", filters=base, fields=["status", "working_hours", "late_entry"], ignore_permissions=True
	)

	# punches for the visible days, so the list can show every IN/OUT of a split shift
	punches = {}
	if rows:
		days = [r.attendance_date for r in rows]
		for log in frappe.get_all(
			"Employee Checkin",
			filters={
				"employee": employee,
				"time": ["between", [f"{min(days)} 00:00:00", f"{max(days)} 23:59:59"]],
			},
			fields=["name", "log_type", "time", "bbhr_office_location", "bbhr_photo"],
			order_by="time asc",
			ignore_permissions=True,
		):
			punches.setdefault(str(getdate(log.time)), []).append(
				{
					"name": log.name,
					"log_type": log.log_type,
					"time": str(log.time),
					"location": log.bbhr_office_location,
					"has_photo": bool(log.bbhr_photo),
				}
			)
	emp = frappe.db.get_value(
		"Employee", employee, ["employee_name", "designation", "department", "image", "default_shift"], as_dict=True
	)

	# per-shift verdicts (morning present, evening absent...) for split-shift staff
	from bb_academy_hrms.api.team import _sessions, _shift_lookup, photo_url, session_summary

	from bb_academy_hrms.utils.no_class import no_class_sessions
	from bb_academy_hrms.utils.session_holiday import session_holidays

	shifts_on = _shift_lookup([frappe._dict(name=employee, default_shift=emp.default_shift)])
	no_class = no_class_sessions([employee], from_date, to_date)
	half_off = session_holidays([employee], from_date, to_date)
	now = now_datetime()
	for r in rows:
		r["punches"] = punches.get(str(r.attendance_date), [])
		logs = [frappe._dict(time=get_datetime(p["time"]), log_type=p["log_type"]) for p in r["punches"]]
		off = r.status == "On Leave"
		nc = no_class.get((employee, getdate(r.attendance_date)), frozenset())
		ho = half_off.get((employee, getdate(r.attendance_date)), frozenset())
		r["sessions"] = _sessions(shifts_on(r.attendance_date).get(employee, []), logs, r.attendance_date, off, now, nc, ho)

	time_gaps(employee, emp.default_shift, rows, now)
	day_verdicts(employee, rows, from_date, to_date)

	types = _shift_types()
	default = types.get(emp.default_shift)
	return {
		"employee": employee,
		"employee_name": emp.employee_name,
		"designation": emp.designation,
		"department": emp.department,
		"image": photo_url(employee, emp.image),
		"from_date": str(from_date),
		"to_date": str(to_date),
		"rows": rows,
		"total": frappe.db.count("Attendance", filters),
		"page": page,
		"page_length": page_length,
		"summary": summarize(all_rows),
		# over the rows returned (a whole month when the calendar asks for it)
		"session_summary": session_summary(rows),
		"gap_summary": {k: sum(1 for r in rows if any(g["kind"] == k for g in r["gaps"])) for k in GAP_KINDS},
		"day_summary": day_summary(rows),
		# allocated shifts (Shift Assignments); HRMS falls back to the default shift when none applies
		"shifts": employee_shifts(employee, types),
		# weekdays they come in (Monday = 0), from their holiday list's weekly offs
		"work_days": work_days([frappe._dict(name=employee)])[employee],
		"default_shift": {"name": default.name, "start": hhmm(default.start), "end": hhmm(default.end)}
		if default
		else None,
		"today": today(),
	}


def day_verdicts(employee, rows, from_date, to_date):
	"""Set r["perfect"] / r["imperfect"] / r["permission"] on each row.

	Perfect: present (or WFH) with no late arrival, early exit, time away in between or missed shift.
	Imperfect: absent, half day, or present with any of those. Leave days are neither."""
	from bb_academy_hrms.api.team import _is_partial
	from bb_academy_hrms.utils import penalties as pen

	permits = pen.approved_permissions([employee], from_date, to_date)
	for r in rows:
		p = permits.get((employee, getdate(r.attendance_date)))
		r["permission"] = bool(p and (p["leave"] is not None or p["times"]))
		flawed = bool(r.get("gaps")) or _is_partial(r)
		# a day HR called off entirely (No Class in every session) is neither perfect nor imperfect
		called_off = bool(r.get("sessions")) and all(x["status"] == "no_class" for x in r["sessions"])
		r["imperfect"] = not called_off and (r.status in ("Absent", "Half Day") or (r.status in ("Present", "Work From Home") and flawed))
		r["perfect"] = r.status in ("Present", "Work From Home") and not flawed


def day_summary(rows):
	"""Perfect / imperfect day counts over the rows, with how many were late, absent, half day
	and covered by an approved permission."""
	return {
		"perfect": sum(1 for r in rows if r["perfect"]),
		"imperfect": sum(1 for r in rows if r["imperfect"]),
		"late": sum(1 for r in rows if any(g["kind"] == "late" for g in r["gaps"])),
		"absent": sum(1 for r in rows if r.status == "Absent" and not all(x["status"] == "no_class" for x in r.get("sessions") or [{"status": ""}])),
		"half_day": sum(1 for r in rows if r.status == "Half Day"),
		"permission": sum(1 for r in rows if r["permission"]),
	}


def time_gaps(employee, default_shift, rows, now):
	"""Set r["gaps"]: late arrival / early exit / away-in-between time per day, from the punches
	against the day's shift sessions (same rules and grace periods as the pay cuts)."""
	from bb_academy_hrms.api.shifts import time12
	from bb_academy_hrms.utils import penalties as pen
	from bb_academy_hrms.utils.no_class import no_class_sessions
	from bb_academy_hrms.utils.session_holiday import session_holidays

	for r in rows:
		r["gaps"] = []
	days = [getdate(r.attendance_date) for r in rows if r.status not in ("Absent", "On Leave")]
	if not days:
		return
	types = pen.shift_types()
	shifts_on = pen.shift_lookup([frappe._dict(name=employee, default_shift=default_shift)], types)
	permits = pen.approved_permissions([employee], min(days), max(days))
	logs = pen._logs([employee], min(days), max(days)).get(employee, [])
	no_class = no_class_sessions([employee], min(days), max(days))
	half_off = session_holidays([employee], min(days), max(days))
	for r in rows:
		d = getdate(r.attendance_date)
		if d not in days or d > getdate(now):
			continue
		segs = pen.active_segments(pen.day_segments(shifts_on(employee, d)), no_class.get((employee, d), ()))
		segs = pen.active_segments(segs, half_off.get((employee, d), ()))
		if not segs:
			continue
		day_start = get_datetime(f"{d} 00:00:00")
		todays = pen._day_logs(logs, day_start, segs)
		if not todays:
			continue
		result = pen.analyze_day(segs, pen.worked_spans(todays, day_start, segs), permits.get((employee, d), {"times": []})["times"])
		now_min = (now - day_start).total_seconds() / 60
		r["gaps"] = [
			{
				"kind": g.kind,
				"from": time12(g.start),
				"to": time12(g.end),
				"minutes": g.minutes,
				"permitted": g.permitted,
				"session": g.session,
			}
			for g in result.gaps
			if g.kind in GAP_KINDS and g.end <= now_min  # today: only time already gone by
		]
