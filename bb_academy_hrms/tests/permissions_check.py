"""Permission rules and payroll deductions, against the real site - nothing is ever committed.

    bench --site <site> execute bb_academy_hrms.tests.permissions_check.run

One transaction, rolled back at the end; frappe.db.commit is patched to raise. Uses a real
split-shift employee (two sessions a day) and builds a month of punches for them.
"""

import traceback
from datetime import datetime, timedelta

import frappe
from frappe.utils import add_days, flt, getdate, today

from bb_academy_hrms.tests.integration import Fail, _make_user, check, raises
from bb_academy_hrms.utils import penalties

MONTH = (getdate("2026-11-01"), getdate("2026-11-30"))


# ------------------------------------------------------------------ pure rules
def seg(start, end, late=15, early=15):
	return frappe._dict(start=start, end=end, late_grace=late, early_grace=early, window=30, shift_type="T")


def t_parse_sessions(ctx):
	st = frappe._dict(name="BBA 5:45 AM - 7:15 AM & 6:15 PM - 9:45 PM", start_time="05:45:00", end_time="21:45:00")
	check(penalties.segments_of(st) == [(345, 435), (1095, 1305)], penalties.segments_of(st))
	st = frappe._dict(name="6.15 am to 7.45 am", start_time="06:15:00", end_time="07:45:00")
	check(penalties.segments_of(st) == [(375, 465)], "fallback to start/end")
	st = frappe._dict(name="BBA 10:00 PM - 6:00 AM", start_time="22:00:00", end_time="06:00:00")
	check(penalties.segments_of(st) == [(1320, 1800)], "overnight")


def t_analyze_rules(ctx):
	segs = [seg(420, 615), seg(990, 1305)]  # 7:00-10:15, 4:30-9:45
	full = [(420, 615), (990, 1305)]
	r = penalties.analyze_day(segs, full, [])
	check(not r.absent and r.permitted == 0 and r.unpermitted == 0, "full day")
	r = penalties.analyze_day(segs, [(430, 615), (990, 1305)], [])
	check(r.unpermitted == 0, "10 min late is inside the 15 min grace")
	r = penalties.analyze_day(segs, [(450, 615), (990, 1305)], [])
	check(r.unpermitted == 30 and r.gaps[0].kind == "late", r)
	r = penalties.analyze_day(segs, [(450, 615), (990, 1305)], [(420, 450, True)])
	check(r.permitted == 30 and r.unpermitted == 0, "informed late permission is 1x")
	r = penalties.analyze_day(segs, [(450, 615), (990, 1305)], [(420, 450, False)])
	check(r.permitted == 0 and r.unpermitted == 30, "permission not informed is 2x")
	r = penalties.analyze_day(segs, [(420, 540), (580, 615), (990, 1305)], [(540, 570, True)])
	check(r.gaps[0].kind == "between" and r.permitted == 30 and r.unpermitted == 10, r)
	r = penalties.analyze_day(segs, [(420, 615), (990, 1260)], [])
	check(r.gaps[0].kind == "early" and r.unpermitted == 45, r)
	r = penalties.analyze_day(segs, [(420, 615)], [])
	check(r.gaps[0].kind == "missed" and r.unpermitted == 315, "skipped evening session")
	r = penalties.analyze_day(segs, [], [])
	check(r.absent, "no punches is absent")
	# forgotten check-out counts to the end of that session
	day = datetime(2026, 11, 2)
	logs = [frappe._dict(log_type="IN", time=day + timedelta(minutes=420)), frappe._dict(log_type="OUT", time=day + timedelta(minutes=615)), frappe._dict(log_type="IN", time=day + timedelta(minutes=990))]
	check(penalties.worked_spans(logs, day, segs) == [(420, 615), (990, 1305)], "open IN runs to session end")


# ------------------------------------------------------------------ site flow
def _punches(emp, d, pairs):
	for a, b in pairs:
		for t, kind in ((a, "IN"), (b, "OUT")):
			doc = frappe.new_doc("Employee Checkin")
			doc.employee, doc.log_type = emp, kind
			doc.time = datetime.combine(getdate(d), datetime.min.time()) + timedelta(minutes=t)
			doc.flags.ignore_permissions = True
			doc.insert()


def _hr_record(ctx, ptype, d, **kw):
	from bb_academy_hrms.api import permissions as api

	frappe.set_user(ctx.users["hr"])
	try:
		return api.create_request(ptype, str(d), "test", employee=ctx.e, **kw)
	finally:
		frappe.set_user("Administrator")


def _setup():
	settings = frappe.get_single("BB HR Settings")
	settings.permission_rules_from = MONTH[0]
	settings.save(ignore_permissions=True)
	frappe.clear_document_cache("BB HR Settings", "BB HR Settings")

	e = "BB-005"  # 7:00-10:15 AM & 4:30-9:45 PM, Sundays off, monthly pay
	segs = penalties.day_segments(penalties.shift_lookup(penalties._employees([e]))(e, MONTH[0]))
	check([(s.start, s.end) for s in segs] == [(420, 615), (990, 1305)], f"unexpected shift for {e}: {segs}")
	mgr = frappe.get_all("Employee", filters={"status": "Active", "name": ["!=", e]}, pluck="name", order_by="name", limit=1)[0]
	users = {
		"e": _make_user("bbhr.perm.e@test.invalid", "Perm E"),
		"mgr": _make_user("bbhr.perm.mgr@test.invalid", "Perm Mgr"),
		"other": _make_user("bbhr.perm.other@test.invalid", "Perm Other"),
		"hr": _make_user("bbhr.perm.hr@test.invalid", "Perm HR", roles=("HR User",)),
	}
	frappe.db.set_value("Employee", e, {"user_id": users["e"], "designation": "TEACHING"}, update_modified=False)
	frappe.db.set_value("Employee", mgr, {"user_id": users["mgr"], "designation": "Manager"}, update_modified=False)

	# a clean month: no punches, attendance, requests, slips
	for name in frappe.get_all("Attendance", {"employee": e, "attendance_date": ["between", MONTH], "docstatus": 1}, pluck="name"):
		frappe.get_doc("Attendance", name).cancel()
	frappe.db.delete("Attendance", {"employee": e, "attendance_date": ["between", MONTH]})
	frappe.db.delete("Employee Checkin", {"employee": e, "time": ["between", [f"{MONTH[0]} 00:00:00", f"{MONTH[1]} 23:59:59"]]})
	frappe.db.delete("BB HR Permission Request", {"employee": e})
	frappe.db.delete("Leave Application", {"employee": e, "from_date": ["<=", MONTH[1]], "to_date": [">=", MONTH[0]]})
	frappe.db.delete("Salary Slip", {"employee": e, "start_date": MONTH[0]})

	holidays = penalties._holidays(penalties._employees([e]), *MONTH)[e]
	special = {}
	d = MONTH[0]
	working = []
	while d <= MONTH[1]:
		if d not in holidays:
			working.append(d)
		d += timedelta(days=1)
	check(len(working) >= 8, "need 8 working days in the month")
	w = working
	special = {
		w[0]: [(450, 615), (990, 1305)],  # 30 min late, no permission -> 30 x2
		w[1]: [(450, 615), (990, 1305)],  # 30 min late, informed permission -> 30 x1
		w[2]: [(420, 540), (580, 615), (990, 1305)],  # away 9:00-9:40, permission 9:00-9:30 -> 30 x1, 10 x2
		w[3]: [],  # absent, no permission -> extra day
		w[4]: [],  # absent, approved informed leave -> unpaid leave only
		w[5]: [],  # absent, approved leave not informed -> extra day
		w[6]: [(420, 615)],  # skipped evening session -> 315 x2
	}
	for d in working:
		_punches(e, d, special.get(d, [(420, 615), (990, 1305)]))
	return frappe._dict(e=e, mgr=mgr, users=users, w=w)


def t_self_service_rules(ctx):
	from bb_academy_hrms.api import permissions as api

	frappe.set_user(ctx.users["e"])
	raises(frappe.ValidationError, api.create_request, "Late Arrival", str(ctx.w[0]), "late", to_time="07:30", contains="already started")
	future = add_days(today(), 1)
	while not penalties.day_segments(penalties.shift_lookup(penalties._employees([ctx.e]))(ctx.e, future)) or getdate(future) in penalties._holidays(penalties._employees([ctx.e]), future, future)[ctx.e]:
		future = add_days(future, 1)
	r = api.create_request("In Between", str(future), "bank", from_time="18:00", to_time="18:30")
	check(r["informed"] and r["status"] == "Pending" and r["minutes"] == 30 and r["session"] == "4:30 PM - 9:45 PM", r)
	raises(frappe.ValidationError, api.create_request, "Early Exit", str(future), "x", from_time="18:15", contains="overlaps")
	raises(frappe.ValidationError, api.create_request, "In Between", str(future), "x", from_time="11:00", to_time="11:30", contains="inside one shift session")
	late = api.create_request("Late Arrival", str(future), "bus", to_time="07:20")
	check(late["from_time"] == "07:00" and late["minutes"] == 20, late)
	raises(frappe.PermissionError, api.decide, r["name"], "approve", confirmed=1)  # own request

	frappe.set_user(ctx.users["other"])
	raises(frappe.PermissionError, api.get_approvals)

	frappe.set_user(ctx.users["mgr"])
	rows = api.get_approvals()["rows"]
	check(any(x["name"] == r["name"] and x["can_decide"] for x in rows), "manager sees the team request")
	raises(frappe.ValidationError, api.decide, r["name"], "reject", contains="why")
	check(api.decide(r["name"], "approve", confirmed=1)["status"] == "Approved", "manager approves")
	check(api.decide(late["name"], "reject", "no")["status"] == "Rejected", "manager rejects")

	frappe.set_user(ctx.users["e"])
	raises(frappe.ValidationError, api.cancel_request, r["name"], contains="already approved")
	frappe.set_user(ctx.users["hr"])
	check(api.cancel_request(r["name"])["status"] == "Cancelled", "HR cancels approved")


def t_session_leave(ctx):
	"""Leave for one shift of a split-shift day: no Leave Application, paid as a permission for that session."""
	from bb_academy_hrms.api import permissions as api

	w = ctx.w
	evening = "4:30 PM - 9:45 PM"
	frappe.set_user(ctx.users["e"])
	future = add_days(today(), 1)
	while not penalties.day_segments(penalties.shift_lookup(penalties._employees([ctx.e]))(ctx.e, future)) or getdate(future) in penalties._holidays(penalties._employees([ctx.e]), future, future)[ctx.e]:
		future = add_days(future, 1)
	r = api.create_request("Leave", str(future), "family", to_date=str(add_days(future, 3)), session=evening)
	check(r["session"] == evening and r["to_date"] == str(getdate(future)) and r["days"] == 0 and r["minutes"] == 315 and r["from_time"] == "16:30", r)
	raises(frappe.ValidationError, api.create_request, "Leave", str(future), "x", session="1:00 PM - 2:00 PM", contains="not one of your shift sessions")
	raises(frappe.ValidationError, api.create_request, "Early Exit", str(future), "x", from_time="21:00", contains="overlaps")
	morning = api.create_request("Late Arrival", str(future), "bus", to_time="07:30", session="7:00 AM - 10:15 AM")
	check(morning["minutes"] == 30, "a morning permission does not clash with an evening leave")
	raises(frappe.ValidationError, api.create_request, "Late Arrival", str(future), "x", to_time="17:00", session="7:00 AM - 10:15 AM", contains="")
	raises(frappe.ValidationError, api.create_request, "Leave", str(future), "x", contains="overlaps")  # whole day clashes

	# payroll: w[6] skipped the evening session, w[3] skipped both
	frappe.set_user("Administrator")
	sl = _hr_record(ctx, "Leave", w[6], session=evening, informed=1)
	check(not frappe.db.get_value("BB HR Permission Request", sl["name"], "leave_application"), "no unpaid Leave Application for a session leave")
	_hr_record(ctx, "Leave", w[3], session="7:00 AM - 10:15 AM", informed=1)
	_hr_record(ctx, "Leave", w[3], session=evening, informed=1)
	days = {getdate(d.date): d for d in penalties.evaluate([ctx.e], *MONTH)[ctx.e]}
	check((days[w[6]].permitted, days[w[6]].unpermitted) == (315, 0), days[w[6]])
	check(days[w[3]].status == "absent" and days[w[3]].absent_penalty == 0, days[w[3]])
	frappe.db.rollback(save_point="bbhr_perm")  # the month test expects none of these requests


def t_month_payroll(ctx):
	w = ctx.w
	_hr_record(ctx, "Late Arrival", w[1], to_time="07:30", informed=1)
	_hr_record(ctx, "In Between", w[2], from_time="09:00", to_time="09:30", informed=1)
	leave = _hr_record(ctx, "Leave", w[4], informed=1)
	_hr_record(ctx, "Leave", w[5], informed=0)
	la = frappe.db.get_value("BB HR Permission Request", leave["name"], "leave_application")
	check(la and frappe.db.get_value("Leave Application", la, "docstatus") == 1, "approved leave creates an unpaid leave application")

	marked = penalties.mark_absences([ctx.e], *MONTH)
	check(marked == 1, f"only {w[3]} gets an Absent mark (leave days are On Leave), got {marked}")
	status = {getdate(a.attendance_date): a.status for a in frappe.get_all("Attendance", {"employee": ctx.e, "docstatus": 1, "attendance_date": ["between", MONTH]}, ["attendance_date", "status"])}
	check(status.get(w[3]) == "Absent" and status.get(w[4]) == "On Leave" and status.get(w[5]) == "On Leave", status)

	days = penalties.evaluate([ctx.e], *MONTH)[ctx.e]
	t = penalties.summarize(days)
	check((t.absent_days, t.permitted_minutes, t.unpermitted_minutes) == (2, 60, 30 + 10 + 315), t)

	slip = frappe.new_doc("Salary Slip")
	slip.employee = ctx.e
	slip.start_date = MONTH[0]
	slip.posting_date = MONTH[1]
	slip.payroll_frequency = "Monthly"
	slip.flags.ignore_permissions = True
	slip.insert()
	check(flt(slip.payment_days) == flt(slip.total_working_days) - 3, f"3 unpaid days: {slip.total_working_days} -> {slip.payment_days}")
	daily = flt(slip.gross_pay) / flt(slip.payment_days)
	rows = {d.salary_component: flt(d.amount) for d in slip.deductions}
	per_min = daily / 510
	expect = {
		"Absent Without Permission": round(2 * daily, 2),
		"Permission Time Cut": round(60 * per_min, 2),
		"Late / Early Without Permission": round(2 * 355 * per_min, 2),
	}
	for k, v in expect.items():
		check(abs(rows.get(k, 0) - v) < 0.02, f"{k}: {rows.get(k)} != {v}")
	check(abs(flt(slip.net_pay) - (flt(slip.gross_pay) - flt(slip.total_deduction))) < 0.01, "net pay recomputed")
	check(slip.bbhr_absent_days == 2 and slip.bbhr_unpermitted_minutes == 355, "slip summary fields")
	# saving again must not double the rows
	slip.save(ignore_permissions=True)
	check(sum(1 for d in slip.deductions if d.salary_component in penalties.COMPONENT_NAMES) == 3, "rows not duplicated")

	# the API shows the breakdown on the payslip
	from bb_academy_hrms.api.salary import _permission_deductions

	pd = _permission_deductions(slip)
	check(pd and len(pd["days"]) == 6 and pd["days"][0]["gaps"][0]["start"] == "07:00", pd)


def t_late_punch_undoes_absent(ctx):
	penalties.mark_absences([ctx.e], ctx.w[3], ctx.w[3])
	check(frappe.db.exists("Attendance", {"employee": ctx.e, "attendance_date": ctx.w[3], "docstatus": 1, "bbhr_auto_absent": 1}), "marked")
	_punches(ctx.e, ctx.w[3], [(420, 615)])
	check(not frappe.db.exists("Attendance", {"employee": ctx.e, "attendance_date": ctx.w[3], "docstatus": 1}), "absent mark removed by a punch")


def t_rules_off(ctx):
	frappe.db.set_single_value("BB HR Settings", "permission_rules_from", None)
	check(penalties.rules_from() is None, f"setting not cleared: {penalties.rules_from()!r}")
	check(penalties.evaluate([ctx.e], *MONTH) == {} and penalties.mark_absences([ctx.e], *MONTH) == 0, "nothing applies while off")


TESTS = [
	("parse split-shift sessions", t_parse_sessions),
	("late / early / in-between / missed rules", t_analyze_rules),
	("raise, approve, reject, cancel", t_self_service_rules),
	("leave for one shift session", t_session_leave),
	("month: absences, leave, minutes -> salary slip", t_month_payroll),
	("a later punch removes the Absent mark", t_late_punch_undoes_absent),
	("rules off when no start date", t_rules_off),
]


def run():
	results = []
	original_commit = frappe.db.commit

	def forbidden_commit(*a, **kw):
		raise RuntimeError("commit attempted during BB HR permission test")

	frappe.db.commit = forbidden_commit
	frappe.db.begin()
	try:
		ctx = _setup()
		for name, fn in TESTS:
			frappe.db.savepoint("bbhr_perm")
			frappe.set_user("Administrator")
			try:
				fn(ctx)
				results.append((name, "PASS", ""))
			except Exception as e:
				frappe.db.rollback(save_point="bbhr_perm")
				results.append((name, "FAIL", str(e) if isinstance(e, Fail) else traceback.format_exc(limit=6)))
	except Exception:
		results.append(("setup", "FAIL", traceback.format_exc(limit=6)))
	finally:
		frappe.set_user("Administrator")
		frappe.db.rollback()
		frappe.db.commit = original_commit
		frappe.clear_document_cache("BB HR Settings", "BB HR Settings")

	width = max(len(n) for n, _s, _d in results)
	for name, status, detail in results:
		print(f"{status}  {name.ljust(width)}  {detail if status == 'FAIL' else ''}")
	print(f"{sum(s == 'PASS' for _n, s, _d in results)}/{len(results)} passed")
