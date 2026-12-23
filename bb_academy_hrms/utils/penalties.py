"""Attendance rules that cut pay: absences and late / early / in-between time, with and without permission.

The rule (Black Building Academy):

  * Absent on a working day (no check-in during the shift):
      - approved Leave permission, raised beforehand  -> 1 day's pay cut (unpaid leave)
        (a Leave for one session of the day counts as a time permission for that session)
      - otherwise                                     -> 2 days' pay cut
  * Time missed inside a shift session (late arrival, early exit, a gap in between,
    a whole session of a split shift skipped):
      - covered by an approved permission raised beforehand -> 1x the pay for those minutes
      - otherwise                                          -> 2x the pay for those minutes

How it reaches the salary slip:

  * Absent days are marked as Attendance "Absent" (or "On Leave" through an unpaid Leave
    Application when the leave was approved). Payroll here is attendance based, so each
    such day already drops one payment day: that is the first 1x.
  * The extra 1x for an absence without permission, and every minute-based cut, are added by
    `apply_to_salary_slip` as deduction rows, with the per-day breakdown kept on the slip.

Rates: a day's pay is gross pay / payment days (monthly staff: monthly pay / working days;
per-day staff: their day rate). A minute's pay is that day's pay / the minutes scheduled
that day across all its sessions.

Sessions: split shifts are one Shift Type whose name lists its sessions, e.g.
"BBA 5:45 AM - 7:15 AM & 6:15 PM - 9:45 PM"; the gap between sessions is not working time.
A shift whose name does not list sessions is one session from start to end.

No Class (utils.no_class): a session HR told the teacher not to come for is unpaid but never
penalised. A day that is No Class in every session is marked Absent (payroll drops it: 1x)
with no extra cut; a No Class session on a day with other sessions costs 1x its minutes. The
other sessions that day are judged as usual.

Nothing here applies before BB HR Settings > "Apply Permission Rules From".
"""

import json
from collections import defaultdict
from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, get_datetime, getdate, today

from bb_academy_hrms.api.shifts import DAY, _assignments, sessions_of, time12, to_minutes
from bb_academy_hrms.utils.no_class import no_class_sessions
from bb_academy_hrms.utils.session_holiday import session_holidays

# key -> (salary component, abbreviation)
COMPONENTS = {
	"absent": ("Absent Without Permission", "AWOP"),
	"permitted": ("Permission Time Cut", "PTC"),
	"unpermitted": ("Late / Early Without Permission", "LEWP"),
	"no_class": ("No Class (Unpaid)", "NCU"),
}
COMPONENT_NAMES = {name for name, _abbr in COMPONENTS.values()}
LWP_LEAVE_TYPE = "Leave Without Pay"

KIND_LABEL = {
	"late": "Late arrival",
	"early": "Early exit",
	"between": "Away in between",
	"missed": "Missed session",
}
# which permission covers which kind of missed time (any approved time permission counts
# toward any gap it overlaps: the times say what was allowed, the type is a label)
TIME_TYPES = ("Late Arrival", "Early Exit", "In Between")


# ----------------------------------------------------------------- settings
def rules_from():
	"""First date the rules apply, or None while HR has not switched them on."""
	value = frappe.db.get_single_value("BB HR Settings", "permission_rules_from", cache=False)
	date = getdate(value) if value else None
	return date if date and date.year > 2000 else None  # a cleared Date field can read back as 0001-01-01


# ----------------------------------------------------------------- sessions
def segments_of(st):
	"""[(start, end)] minutes after midnight of a Shift Type's working sessions, end > start."""
	return sessions_of(st.name, to_minutes(st.start_time), to_minutes(st.end_time))


SHIFT_FIELDS = [
	"name",
	"start_time",
	"end_time",
	"enable_late_entry_marking",
	"late_entry_grace_period",
	"enable_early_exit_marking",
	"early_exit_grace_period",
	"begin_check_in_before_shift_start_time",
]


def shift_types():
	return {t.name: t for t in frappe.get_all("Shift Type", fields=SHIFT_FIELDS, ignore_permissions=True)}


def shift_lookup(employees, types=None):
	"""date -> {employee: [Shift Type]}: the Shift Assignments in force that day, else the default shift."""
	types = types or shift_types()
	assignments = [a for a in _assignments([e.name for e in employees], include_past=True) if a.shift_type in types]
	by_emp = defaultdict(list)
	for a in assignments:
		by_emp[a.employee].append(a)
	defaults = {e.name: e.get("default_shift") for e in employees}

	def on(employee, date):
		date = getdate(date)
		out = []
		for a in by_emp.get(employee, ()):
			if getdate(a.start_date) <= date and (not a.end_date or getdate(a.end_date) >= date):
				if types[a.shift_type] not in out:
					out.append(types[a.shift_type])
		if not out and defaults.get(employee) in types:
			out.append(types[defaults[employee]])
		return out

	return on


def day_segments(shifts):
	"""Every session of the day across the given shift types, earliest first, with grace periods."""
	out = []
	for st in shifts:
		late = cint(st.late_entry_grace_period) if cint(st.enable_late_entry_marking) else 0
		early = cint(st.early_exit_grace_period) if cint(st.enable_early_exit_marking) else 0
		window = cint(st.begin_check_in_before_shift_start_time) if st.begin_check_in_before_shift_start_time is not None else 60
		for a, b in segments_of(st):
			out.append(frappe._dict(start=a, end=b, late_grace=late, early_grace=early, window=window, shift_type=st.name))
	return sorted(out, key=lambda s: s.start)


def active_segments(segs, no_class):
	"""The sessions still to be worked: `segs` minus those in a No Class session (session keys)."""
	if not no_class:
		return segs
	from bb_academy_hrms.api.team import session_of

	return [s for s in segs if session_of(s.start) not in no_class]


def session_label(seg):
	return f"{time12(seg.start)} - {time12(seg.end)}"


# --------------------------------------------------------------- pure rules
def worked_spans(logs, day_start, segs):
	"""IN->OUT spans in minutes after `day_start`.

	An IN that never gets an OUT (forgotten check-out) counts up to the end of the session it
	falls in, so forgetting to punch out is not treated as leaving at the moment of check-in.
	"""
	spans, open_at = [], None

	def minute(t):
		return (get_datetime(t) - day_start).total_seconds() / 60

	for log in logs:
		t = minute(log.time)
		if log.log_type == "IN":
			open_at = t if open_at is None else open_at
		elif log.log_type == "OUT":
			spans.append((open_at if open_at is not None else t, t))
			open_at = None
	if open_at is not None:
		seg = next((s for s in segs if s.end > open_at), None)
		spans.append((open_at, max(open_at, seg.end) if seg else open_at))
	return spans


def _overlap(a, b, intervals):
	return sum(max(0, min(b, y) - max(a, x)) for x, y in intervals)


def missed_intervals(start, end, spans):
	covered = sorted((max(a, start), min(b, end)) for a, b in spans if a < end and b > start)
	out, cur = [], start
	for a, b in covered:
		if a > cur:
			out.append((cur, a))
		cur = max(cur, b)
	if cur < end:
		out.append((cur, end))
	return out


def analyze_day(segs, spans, permits):
	"""Missed time in one day's sessions.

	segs: day_segments(); spans: worked_spans(); permits: [(from, to, informed)] minutes of
	approved time permissions. Returns absent=True when nothing was worked in any session.
	Gaps within the shift's grace period (late entry / early exit grace) are not counted.
	"""
	scheduled = sum(s.end - s.start for s in segs)
	worked = any(a < s.end and b > s.start for s in segs for a, b in spans)
	if not worked:
		return frappe._dict(absent=True, scheduled=scheduled, gaps=[], permitted=0, unpermitted=0)
	informed = [(a, b) for a, b, ok in permits if ok]
	gaps = []
	for s in segs:
		for a, b in missed_intervals(s.start, s.end, spans):
			if a == s.start and b == s.end:
				kind, grace = "missed", 0
			elif a == s.start:
				kind, grace = "late", s.late_grace
			elif b == s.end:
				kind, grace = "early", s.early_grace
			else:
				kind, grace = "between", s.late_grace
			if b - a <= grace:
				continue
			minutes = round(b - a)
			permitted = min(minutes, round(_overlap(a, b, informed)))
			gaps.append(
				frappe._dict(
					kind=kind,
					start=round(a),
					end=round(b),
					minutes=minutes,
					permitted=permitted,
					unpermitted=minutes - permitted,
					session=session_label(s),
				)
			)
	return frappe._dict(
		absent=False,
		scheduled=scheduled,
		gaps=gaps,
		permitted=sum(g.permitted for g in gaps),
		unpermitted=sum(g.unpermitted for g in gaps),
	)


# --------------------------------------------------------------- data access
EMP_FIELDS = ["name", "employee_name", "holiday_list", "default_shift", "date_of_joining", "relieving_date", "company"]


def _employees(names):
	return frappe.get_all("Employee", filters={"name": ["in", list(names) or [""]]}, fields=EMP_FIELDS, ignore_permissions=True)


def _holidays(employees, from_date, to_date):
	from bb_academy_hrms.api.team import _holiday_dates

	return _holiday_dates(employees, from_date, to_date)


def _logs(names, from_date, to_date):
	out = defaultdict(list)
	for log in frappe.get_all(
		"Employee Checkin",
		filters={
			"employee": ["in", list(names) or [""]],
			"time": ["between", [f"{from_date} 00:00:00", f"{add_days(to_date, 1)} 23:59:59.999999"]],
		},
		fields=["employee", "log_type", "time"],
		order_by="time asc, creation asc",
		ignore_permissions=True,
	):
		out[log.employee].append(log)
	return out


def _attendance(names, from_date, to_date):
	return {
		(a.employee, getdate(a.attendance_date)): a
		for a in frappe.get_all(
			"Attendance",
			filters={
				"employee": ["in", list(names) or [""]],
				"attendance_date": ["between", [from_date, to_date]],
				"docstatus": 1,
			},
			fields=["name", "employee", "attendance_date", "status", "leave_type", "bbhr_auto_absent"],
			ignore_permissions=True,
		)
	}


def approved_permissions(names, from_date, to_date):
	"""{(employee, date): {"leave": informed|None, "times": [(from, to, informed)]}} of approved requests."""
	out = defaultdict(lambda: {"leave": None, "times": []})
	rows = frappe.get_all(
		"BB HR Permission Request",
		filters={
			"employee": ["in", list(names) or [""]],
			"status": "Approved",
			"from_date": ["<=", to_date],
		},
		fields=["employee", "permission_type", "session", "from_date", "to_date", "from_time", "to_time", "informed"],
		ignore_permissions=True,
	)
	for r in rows:
		if r.permission_type == "Leave" and not r.session:
			d, end = getdate(r.from_date), getdate(r.to_date or r.from_date)
			while d <= end:
				if d >= getdate(from_date):
					key = out[(r.employee, d)]
					key["leave"] = bool(key["leave"]) or bool(cint(r.informed))
				d += timedelta(days=1)
		elif (r.permission_type in TIME_TYPES or r.session) and r.from_time and getdate(r.from_date) >= getdate(from_date):
			# a time permission, or a Leave for one session only: it covers those minutes
			a, b = to_minutes(r.from_time), to_minutes(r.to_time)
			if b <= a:
				b += DAY
			out[(r.employee, getdate(r.from_date))]["times"].append((a, b, bool(cint(r.informed))))
	return out


def _in_service(emp, date):
	if emp.date_of_joining and date < getdate(emp.date_of_joining):
		return False
	if emp.relieving_date and date > getdate(emp.relieving_date):
		return False
	return True


def _day_logs(logs, day_start, segs):
	"""Punches that belong to this day's shift: from the check-in window before the first session
	to a few hours after the last one (so an overnight shift keeps its after-midnight punches)."""
	if not segs:
		return []
	lo = day_start + timedelta(minutes=segs[0].start - max(segs[0].window, 0))
	hi = day_start + timedelta(minutes=segs[-1].end + 180)
	return [l for l in logs if lo <= get_datetime(l.time) <= hi]


# --------------------------------------------------------------- evaluation
def evaluate(employee_names, from_date, to_date):
	"""Day-by-day verdicts for each employee over from..to (both inclusive, past days only).

	{employee: [day dict]} where each day has date, status and the minutes / days that cost pay.
	Status: holiday | no_shift | not_in_service | on_leave | half_day | no_class | absent | present.
	"""
	from_date, to_date = getdate(from_date), getdate(to_date)
	start = rules_from()
	if not start:
		return {}
	from_date = max(from_date, start)
	to_date = min(to_date, getdate(add_days(today(), -1)))
	if from_date > to_date:
		return {}

	employees = _employees(employee_names)
	names = [e.name for e in employees]
	types = shift_types()
	shifts_on = shift_lookup(employees, types)
	holidays = _holidays(employees, from_date, to_date)
	logs = _logs(names, from_date, to_date)
	attendance = _attendance(names, from_date, to_date)
	permits = approved_permissions(names, from_date, to_date)
	no_class = no_class_sessions(names, from_date, to_date)
	half_off = session_holidays(names, from_date, to_date)

	out = {}
	for emp in employees:
		days = []
		d = from_date
		while d <= to_date:
			days.append(_evaluate_day(emp, d, shifts_on, holidays.get(emp.name, {}), logs[emp.name], attendance, permits, no_class, half_off))
			d += timedelta(days=1)
		out[emp.name] = days
	return out


def _evaluate_day(emp, d, shifts_on, holidays, logs, attendance, permits, no_class=None, half_off=None):
	day = frappe._dict(date=str(d), status="present", absent_penalty=0, permitted=0, unpermitted=0, no_class=0, scheduled=0, gaps=[], note="")
	if not _in_service(emp, d):
		day.status = "not_in_service"
		return day
	if d in holidays:
		day.status, day.note = "holiday", holidays[d]
		return day
	segs = day_segments(shifts_on(emp.name, d))
	if not segs:
		day.status = "no_shift"
		return day
	# a session holiday (e.g. morning off on Thaipoosam) is paid and simply not scheduled
	segs = active_segments(segs, (half_off or {}).get((emp.name, d), ()))
	if not segs:
		day.status, day.note = "holiday", _("Session holiday")
		return day
	day.scheduled = sum(s.end - s.start for s in segs)
	att = attendance.get((emp.name, d))
	permit = permits.get((emp.name, d), {"leave": None, "times": []})

	if att and att.status in ("On Leave", "Half Day", "Work From Home"):
		day.status = {"On Leave": "on_leave", "Half Day": "half_day", "Work From Home": "present"}[att.status]
		day.note = att.leave_type or ""
		if att.status == "On Leave" and att.leave_type == LWP_LEAVE_TYPE and permit["leave"] is False:
			# our unpaid leave took the first 1x; not informed beforehand costs the second
			day.absent_penalty, day.note = 1, _("Leave approved but not informed beforehand")
		return day

	called_off = (no_class or {}).get((emp.name, d), ())
	active = active_segments(segs, called_off)
	if not active:
		# every session called off: unpaid through the Absent mark (or HR's own mark), no penalty
		day.status, day.note = "no_class", _("No class (unpaid, no penalty)")
		return day
	off_minutes = day.scheduled - sum(s.end - s.start for s in active)

	day_start = get_datetime(f"{d} 00:00:00")
	todays = _day_logs(logs, day_start, segs)
	result = analyze_day(active, worked_spans(todays, day_start, active), permit["times"])

	if (att and att.status == "Absent") or (not att and result.absent):
		day.status = "absent"
		covered = _covered_by_times(active, permit["times"])
		if permit["leave"] is None and covered is not None:
			# every session taken off through session leaves / permissions: like a whole-day leave
			permit = {**permit, "leave": covered}
		if permit["leave"] is None:
			day.absent_penalty, day.note = 1, _("Absent without approved leave")
		elif not permit["leave"]:
			day.absent_penalty, day.note = 1, _("Leave approved but not informed beforehand")
		else:
			day.note = _("Approved leave")
		return day

	# came in for the sessions that ran: the called-off ones cost 1x their minutes
	day.no_class = off_minutes

	if att and att.status == "Present" and not todays:
		day.note = _("Marked present by HR")  # HR's call; no punches to measure against
		return day

	day.permitted, day.unpermitted, day.gaps = result.permitted, result.unpermitted, result.gaps
	return day


def _covered_by_times(segs, permits):
	"""None unless approved time permissions cover every minute of every session; then whether all were informed."""
	if not permits or not segs:
		return None
	used = []
	for seg in segs:
		hits = [(a, b, ok) for a, b, ok in permits if a < seg.end and b > seg.start]
		if round(_overlap(seg.start, seg.end, [(a, b) for a, b, _ok in hits])) < seg.end - seg.start:
			return None
		used += hits
	return all(ok for _a, _b, ok in used)


def summarize(days, daily_rate=None):
	"""Totals over evaluate() days; with daily_rate, the money too (rounded to 2 places)."""
	t = frappe._dict(
		absent_days=0,
		permitted_minutes=0,
		unpermitted_minutes=0,
		no_class_minutes=0,
		absent_amount=0.0,
		permitted_amount=0.0,
		unpermitted_amount=0.0,
		no_class_amount=0.0,
	)
	for d in days:
		t.absent_days += d.absent_penalty
		t.permitted_minutes += d.permitted
		t.unpermitted_minutes += d.unpermitted
		t.no_class_minutes += d.get("no_class", 0)
		if daily_rate and d.scheduled:
			per_minute = daily_rate / d.scheduled
			t.absent_amount += d.absent_penalty * daily_rate
			t.permitted_amount += d.permitted * per_minute
			t.unpermitted_amount += 2 * d.unpermitted * per_minute
			t.no_class_amount += d.get("no_class", 0) * per_minute
	for k in ("absent_amount", "permitted_amount", "unpermitted_amount", "no_class_amount"):
		t[k] = round(t[k], 2)
	return t


# --------------------------------------------------------------- marking absences
def mark_absences(employee_names=None, from_date=None, to_date=None):
	"""Mark Attendance "Absent" for working days with no check-in in the shift and no attendance yet.

	Idempotent. Days with an approved Leave permission are skipped (their unpaid Leave
	Application marks them On Leave). Returns the number of days marked.
	"""
	start = rules_from()
	if not start:
		return 0
	yesterday = getdate(add_days(today(), -1))
	from_date = max(getdate(from_date or yesterday), start)
	to_date = min(getdate(to_date or yesterday), yesterday)
	if from_date > to_date:
		return 0
	if employee_names is None:
		employee_names = frappe.get_all("Employee", filters={"status": "Active"}, pluck="name", ignore_permissions=True)
	verdicts = evaluate(employee_names, from_date, to_date)
	attendance = _attendance(list(verdicts), from_date, to_date)
	permits = approved_permissions(list(verdicts), from_date, to_date)
	types, emps = shift_types(), {e.name: e for e in _employees(list(verdicts))}
	shifts_on = shift_lookup(list(emps.values()), types)
	marked = 0
	for employee, days in verdicts.items():
		for day in days:
			d = getdate(day.date)
			# a day called off in every session is marked Absent too: that is what makes it unpaid
			if day.status not in ("absent", "no_class") or (employee, d) in attendance or permits.get((employee, d), {}).get("leave") is not None:
				continue
			if frappe.db.exists("Attendance", {"employee": employee, "attendance_date": d, "docstatus": ["!=", 2]}):
				continue
			shifts = shifts_on(employee, d)
			doc = frappe.new_doc("Attendance")
			doc.employee = employee
			doc.attendance_date = d
			doc.company = emps[employee].company
			doc.status = "Absent"
			doc.shift = shifts[0].name if shifts else None
			doc.bbhr_auto_absent = 1
			doc.flags.ignore_permissions = True
			previous = frappe.flags.mute_messages
			frappe.flags.mute_messages = True
			try:
				doc.insert()
				doc.submit()
				marked += 1
			except Exception:
				frappe.log_error(title=f"BB HR: could not mark {employee} absent on {d}")
			finally:
				frappe.flags.mute_messages = previous
	return marked


def daily_mark_absences():
	"""Scheduler: yesterday's absences."""
	if rules_from():
		mark_absences()
		frappe.db.commit()


def undo_auto_absence(employee, date):
	"""A punch arrived for a day we marked Absent (late device sync, say): drop our Absent mark."""
	for name in frappe.get_all(
		"Attendance",
		filters={"employee": employee, "attendance_date": date, "docstatus": 1, "status": "Absent", "bbhr_auto_absent": 1},
		pluck="name",
		ignore_permissions=True,
	):
		doc = frappe.get_doc("Attendance", name)
		doc.flags.ignore_permissions = True
		doc.cancel()
		frappe.delete_doc("Attendance", name, force=True, ignore_permissions=True)


def on_checkin_insert(doc, method=None):
	if doc.employee and doc.time:
		undo_auto_absence(doc.employee, getdate(doc.time))


# --------------------------------------------------------------- salary slip
def before_salary_slip_validate(doc, method=None):
	"""Make sure the period's absences are marked before HRMS counts payment days."""
	if doc.docstatus != 0 or not rules_from() or not doc.employee or not doc.start_date or not doc.end_date:
		return
	try:
		mark_absences([doc.employee], doc.start_date, doc.end_date)
	except Exception:
		frappe.log_error(title=f"BB HR: marking absences for {doc.employee} failed")


def apply_to_salary_slip(doc, method=None):
	"""Add the permission deductions to a draft salary slip (runs after HRMS's own validate)."""
	if doc.docstatus != 0:
		return
	had_rows = any(d.salary_component in COMPONENT_NAMES for d in doc.deductions)
	doc.set("deductions", [d for d in doc.deductions if d.salary_component not in COMPONENT_NAMES])
	for f in ("bbhr_absent_days", "bbhr_permitted_minutes", "bbhr_unpermitted_minutes"):
		doc.set(f, 0)
	doc.bbhr_penalty_details = None

	days = evaluate([doc.employee], doc.start_date, doc.end_date).get(doc.employee) if doc.employee else None
	if days:
		payment_days = flt(doc.payment_days)
		daily = flt(doc.gross_pay) / payment_days if payment_days else 0
		t = summarize(days, daily)
		doc.bbhr_absent_days = t.absent_days
		doc.bbhr_permitted_minutes = t.permitted_minutes
		doc.bbhr_unpermitted_minutes = t.unpermitted_minutes
		doc.bbhr_penalty_details = json.dumps(
			{
				"daily_rate": round(daily, 2),
				"days": [
					{k: d[k] for k in ("date", "status", "absent_penalty", "permitted", "unpermitted", "no_class", "scheduled", "note")}
					| {"gaps": [dict(g) for g in d.gaps]}
					for d in days
					if d.absent_penalty or d.permitted or d.unpermitted or d.no_class
				],
			}
		)
		# never cut below zero: our rows come last and are capped by what is left
		room = max(flt(doc.gross_pay) - sum(flt(d.amount) for d in doc.deductions), 0)
		for key, amount in (
			("absent", t.absent_amount),
			("permitted", t.permitted_amount),
			("unpermitted", t.unpermitted_amount),
			("no_class", t.no_class_amount),
		):
			amount = min(amount, room)
			if amount <= 0:
				continue
			room -= amount
			_add_deduction(doc, COMPONENTS[key][0], amount)

	if days or had_rows:
		doc.set_net_pay()
		doc.compute_year_to_date()
		doc.compute_month_to_date()
		doc.compute_component_wise_year_to_date()


def _add_deduction(doc, component, amount):
	from hrms.payroll.doctype.salary_slip.salary_slip import get_salary_component_data

	data = get_salary_component_data(component)
	row = doc.append("deductions")
	for attr in ("salary_component", "abbr", "depends_on_payment_days", "do_not_include_in_total", "do_not_include_in_accounts", "is_tax_applicable"):
		row.set(attr, data.get(attr))
	row.depends_on_payment_days = 0
	row.default_amount = amount
	row.additional_amount = 0
	row.amount = flt(amount, row.precision("amount"))


# --------------------------------------------------------------- setup
def ensure_components():
	"""The BB HR deduction components (see COMPONENTS), posting to the same account as Basic for each company."""
	accounts = (
		frappe.get_all("Salary Component Account", filters={"parent": "Basic"}, fields=["company", "account"], ignore_permissions=True)
		if frappe.db.exists("Salary Component", "Basic")
		else []
	)
	for name, abbr in COMPONENTS.values():
		if frappe.db.exists("Salary Component", name):
			doc = frappe.get_doc("Salary Component", name)
		else:
			doc = frappe.new_doc("Salary Component")
			doc.salary_component = name
			doc.salary_component_abbr = abbr
		doc.type = "Deduction"
		doc.depends_on_payment_days = 0
		doc.remove_if_zero_valued = 1
		doc.description = _("Added by BB HR from attendance and permissions; see the slip's Permission Deductions section.")
		have = {a.company for a in doc.accounts}
		for a in accounts:
			if a.company not in have:
				doc.append("accounts", {"company": a.company, "account": a.account})
		doc.flags.ignore_permissions = True
		doc.save()
