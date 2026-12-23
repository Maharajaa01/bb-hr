"""Leave and time permissions: employees raise them, their manager or HR decides.

Types
  * Leave         - whole working days, from_date .. to_date; or, on one day, a single shift
                    session (e.g. only the evening part of a split shift). A session leave is
                    paid like a time permission covering that whole session (no Leave Application).
  * Late Arrival  - from the start of a shift session to the time they expect to arrive.
  * Early Exit    - from the time they leave to the end of the session.
  * In Between    - a gap inside one session (from .. to), e.g. 11:00 AM - 11:45 AM.

"Informed" means the request was raised before the leave / permission time began. Payroll
(utils/penalties.py) cuts 1x pay for approved and informed permissions, 2x otherwise.
Employees can only raise requests before the time starts; HR can record one afterwards
(for a phone call, say) and say whether the employee did inform in time.

Approving a Leave creates and submits an unpaid ("Leave Without Pay") Leave Application,
which marks the days On Leave and so drops them from payment days: the 1x cut.
"""

from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import cint, get_datetime, getdate, now_datetime, today

from bb_academy_hrms.api.shifts import DAY, hhmm, time12, to_minutes
from bb_academy_hrms.utils import penalties
from bb_academy_hrms.utils import permissions as perm
from bb_academy_hrms.utils.session_holiday import session_holidays

DOCTYPE = "BB HR Permission Request"
TYPES = ("Leave", "Late Arrival", "Early Exit", "In Between")
TIME_TYPES = ("Late Arrival", "Early Exit", "In Between")
OPEN = ("Pending", "Approved")
MAX_LEAVE_DAYS = 31
LIST_FIELDS = [
	"name",
	"employee",
	"employee_name",
	"department",
	"permission_type",
	"status",
	"informed",
	"from_date",
	"to_date",
	"days",
	"session",
	"from_time",
	"to_time",
	"minutes",
	"reason",
	"approver",
	"decided_on",
	"approver_remarks",
	"creation",
	"owner",
]


# ------------------------------------------------------------------ sessions
def _employee_row(employee):
	return frappe.db.get_value(
		"Employee",
		employee,
		["name", "employee_name", "holiday_list", "default_shift", "date_of_joining", "relieving_date", "company", "status", "user_id"],
		as_dict=True,
	)


def sessions_on(employee, date):
	"""(holiday description or None, [session]) for one employee and date."""
	emp = _employee_row(employee)
	date = getdate(date)
	holiday = penalties._holidays([emp], date, date).get(emp.name, {}).get(date)
	all_segs = penalties.day_segments(penalties.shift_lookup([emp])(emp.name, date))
	# a session holiday (e.g. morning off on Thaipoosam) needs no permission
	segs = penalties.active_segments(all_segs, session_holidays([emp.name], date, date).get((emp.name, date), ()))
	if all_segs and not segs and not holiday:
		holiday = _("Session holiday")
	return holiday, segs


def _session_json(seg):
	return {"start": hhmm(seg.start), "end": hhmm(seg.end), "label": penalties.session_label(seg), "minutes": seg.end - seg.start, "shift_type": seg.shift_type}


def _placed(value, seg):
	"""A clock time ("HH:MM[:SS]" or timedelta) as minutes on the session's own timeline (overnight aware)."""
	m = to_minutes(value)
	return m + DAY if m < seg.start and m + DAY <= seg.end else m


def _resolve_time(doc, segs):
	"""Pick the session the times belong to and normalise from/to; returns (seg, from, to) in minutes."""
	t = doc.permission_type
	if t == "Late Arrival":
		if not doc.to_time:
			frappe.throw(_("Enter the time you expect to arrive."), title=_("Arrival Time Needed"))
		for s in segs:
			b = _placed(doc.to_time, s)
			if s.start < b <= s.end:
				return s, s.start, b
		frappe.throw(_("{0} is not inside any of your shift sessions on this day.").format(time12(to_minutes(doc.to_time))), title=_("Check the Time"))
	if t == "Early Exit":
		if not doc.from_time:
			frappe.throw(_("Enter the time you will leave."), title=_("Leaving Time Needed"))
		for s in segs:
			a = _placed(doc.from_time, s)
			if s.start <= a < s.end:
				return s, a, s.end
		frappe.throw(_("{0} is not inside any of your shift sessions on this day.").format(time12(to_minutes(doc.from_time))), title=_("Check the Time"))
	# In Between
	if not doc.from_time or not doc.to_time:
		frappe.throw(_("Enter when you will step out and when you will be back."), title=_("Times Needed"))
	for s in segs:
		a, b = _placed(doc.from_time, s), _placed(doc.to_time, s)
		if s.start <= a < b <= s.end:
			return s, a, b
	frappe.throw(
		_("Both times must be inside one shift session, and the return time after the leaving time. Your sessions that day: {0}.").format(
			", ".join(penalties.session_label(s) for s in segs)
		),
		title=_("Check the Times"),
	)


def is_session_leave(doc):
	return doc.permission_type == "Leave" and bool(doc.session)


def _pick_session(doc, segs):
	"""Narrow the day's sessions to the one the employee chose (doc.session is its label)."""
	if not doc.session:
		return segs
	chosen = [s for s in segs if penalties.session_label(s) == doc.session]
	if not chosen:
		frappe.throw(
			_("{0} is not one of your shift sessions on {1}. Your sessions that day: {2}.").format(
				doc.session, frappe.format(doc.from_date, "Date"), ", ".join(penalties.session_label(s) for s in segs)
			),
			title=_("Check the Shift"),
		)
	return chosen


def _working_days(emp, from_date, to_date):
	"""Dates in the range with a shift and no holiday."""
	holidays = penalties._holidays([emp], from_date, to_date).get(emp.name, {})
	on = penalties.shift_lookup([emp])
	out, d = [], getdate(from_date)
	while d <= getdate(to_date):
		if d not in holidays and on(emp.name, d):
			out.append(d)
		d += timedelta(days=1)
	return out


def _start_moment(doc, segs_first_day):
	"""When the leave / permission time begins, for the 'informed beforehand' check."""
	day = get_datetime(f"{getdate(doc.from_date)} 00:00:00")
	if doc.permission_type == "Leave" and not doc.session:
		return day + timedelta(minutes=segs_first_day[0].start) if segs_first_day else day
	return day + timedelta(minutes=doc._from_minutes)


# ------------------------------------------------------------------ validation (DocType hooks)
def validate_request(doc):
	if doc.permission_type not in TYPES:
		frappe.throw(_("Choose Leave, Late Arrival, Early Exit or In Between."))
	emp = _employee_row(doc.employee)
	if not emp:
		frappe.throw(_("Employee {0} not found.").format(doc.employee))
	before = doc.get_doc_before_save()
	doc.reason = (doc.reason or "").strip()
	if not doc.reason:
		frappe.throw(_("Write a short reason."), title=_("Reason Needed"))

	if before and before.status != "Pending":
		for f in ("employee", "permission_type", "from_date", "to_date", "session", "from_time", "to_time"):
			if str(before.get(f) or "") != str(doc.get(f) or ""):
				frappe.throw(_("A decided request cannot be changed. Cancel it and raise a new one."), title=_("Already Decided"))
	if before and before.status in ("Rejected", "Cancelled") and doc.status != before.status:
		frappe.throw(_("A {0} request cannot be reopened. Raise a new one.").format(_(before.status).lower()), title=_("Closed"))

	doc.from_date = getdate(doc.from_date)
	doc.session = (doc.session or "").strip() or None
	if is_session_leave(doc) and len(sessions_on(emp.name, doc.from_date)[1]) <= 1:
		doc.session = None  # only one session that day: that is a whole-day leave
	if is_session_leave(doc):
		doc.to_date = doc.from_date
		holiday, segs = sessions_on(emp.name, doc.from_date)
		if holiday:
			frappe.throw(_("{0} is a holiday for you ({1}).").format(frappe.format(doc.from_date, "Date"), holiday), title=_("Holiday"))
		if not segs:
			frappe.throw(_("You have no shift on {0}.").format(frappe.format(doc.from_date, "Date")), title=_("No Shift"))
		seg = _pick_session(doc, segs)[0]
		doc.from_time, doc.to_time = hhmm(seg.start) + ":00", hhmm(seg.end) + ":00"
		doc.minutes = seg.end - seg.start
		doc.days = 0
		doc._from_minutes = seg.start
		first_segs = segs
	elif doc.permission_type == "Leave":
		doc.to_date = getdate(doc.to_date or doc.from_date)
		if doc.to_date < doc.from_date:
			frappe.throw(_("The end date is before the start date."), title=_("Check the Dates"))
		if (doc.to_date - doc.from_date).days + 1 > MAX_LEAVE_DAYS:
			frappe.throw(_("One request can cover at most {0} days.").format(MAX_LEAVE_DAYS), title=_("Too Long"))
		working = _working_days(emp, doc.from_date, doc.to_date)
		if not working:
			frappe.throw(_("There are no working days in these dates (holidays or no shift)."), title=_("Nothing to Take Off"))
		doc.days = len(working)
		doc.session = doc.from_time = doc.to_time = None
		doc.minutes = 0
		first_segs = sessions_on(emp.name, working[0])[1]
		doc._from_minutes = first_segs[0].start if first_segs else 0
	else:
		doc.to_date = doc.from_date
		holiday, segs = sessions_on(emp.name, doc.from_date)
		if holiday:
			frappe.throw(_("{0} is a holiday for you ({1}).").format(frappe.format(doc.from_date, "Date"), holiday), title=_("Holiday"))
		if not segs:
			frappe.throw(_("You have no shift on {0}.").format(frappe.format(doc.from_date, "Date")), title=_("No Shift"))
		seg, a, b = _resolve_time(doc, _pick_session(doc, segs))
		doc.from_time, doc.to_time = hhmm(a) + ":00", hhmm(b) + ":00"
		doc.minutes = b - a
		doc.session = penalties.session_label(seg)
		doc.days = 0
		doc._from_minutes = a
		first_segs = segs

	if doc.is_new():
		if doc.flags.informed is not None:
			doc.informed = cint(doc.flags.informed)  # HR recording it, says whether it was informed in time
		else:
			doc.informed = cint(now_datetime() < _start_moment(doc, first_segs))
			if doc.flags.self_service and not doc.informed:
				frappe.throw(
					_("That time has already started. Permission must be asked before it begins; ask HR to record it if you informed them."),
					title=_("Too Late to Ask"),
				)
	if doc.status in OPEN:
		_check_overlap(doc)
	if before and before.status != doc.status and doc.status in ("Approved", "Rejected"):
		_assert_can_decide(doc)
		doc.approver = frappe.session.user
		doc.decided_on = now_datetime()


def _check_overlap(doc):
	others = frappe.get_all(
		DOCTYPE,
		filters={
			"employee": doc.employee,
			"status": ["in", OPEN],
			"name": ["!=", doc.name or ""],
			"from_date": ["<=", doc.to_date],
			"to_date": [">=", doc.from_date],
		},
		fields=["name", "permission_type", "session", "from_date", "to_date", "from_time", "to_time"],
		ignore_permissions=True,
	)
	for o in others:
		clash = (doc.permission_type == "Leave" and not doc.session) or (o.permission_type == "Leave" and not o.session)
		if not clash:
			a, b = to_minutes(doc.from_time), to_minutes(doc.to_time)
			x, y = to_minutes(o.from_time), to_minutes(o.to_time)
			clash = a < y and x < b
		if clash:
			frappe.throw(
				_("This overlaps your {0} request {1} for {2}. Cancel that one first or pick another time.").format(
					_(o.permission_type), o.name, frappe.format(o.from_date, "Date")
				),
				title=_("Already Requested"),
			)


def _assert_can_decide(doc):
	if frappe.flags.in_test or frappe.session.user == "Administrator":
		return
	s = perm.scope()
	if s.employee and s.employee.name == doc.employee:
		frappe.throw(_("You cannot approve or reject your own request."), frappe.PermissionError, title=_("Not Allowed"))
	if not (s.is_hr or doc.employee in (s.subordinates or [])):
		frappe.throw(_("Only HR, the Managing Director, Senior Manager or Manager can decide {0}'s request.").format(doc.employee_name), frappe.PermissionError, title=_("Not Allowed"))


def after_status_change(doc):
	before = doc.get_doc_before_save()
	old = before.status if before else None
	if old == doc.status:
		return
	if doc.permission_type == "Leave" and not doc.session and doc.status == "Approved" and not doc.leave_application:
		doc.db_set("leave_application", _create_leave_application(doc), update_modified=False)
	elif old == "Approved" and doc.leave_application:
		_cancel_leave_application(doc.leave_application)
		doc.db_set("leave_application", None, update_modified=False)


def before_delete(doc):
	if doc.status == "Approved":
		frappe.throw(_("Cancel the approved request instead of deleting it."), title=_("Approved"))


def _create_leave_application(doc):
	from hrms.hr.doctype.leave_application.leave_application import AttendanceAlreadyMarkedError

	if not frappe.db.exists("Leave Type", penalties.LWP_LEAVE_TYPE):
		frappe.throw(_("The {0} leave type is missing. Ask HR to create it (Is Leave Without Pay ticked).").format(penalties.LWP_LEAVE_TYPE))
	la = frappe.new_doc("Leave Application")
	la.employee = doc.employee
	la.leave_type = penalties.LWP_LEAVE_TYPE
	la.from_date, la.to_date = doc.from_date, doc.to_date
	la.description = _("{0} (BB HR permission {1})").format(doc.reason, doc.name)
	la.status = "Approved"
	la.leave_approver = frappe.session.user if frappe.session.user != "Administrator" else None
	la.company = frappe.db.get_value("Employee", doc.employee, "company")
	la.posting_date = today()
	la.follow_via_email = 0
	la.flags.ignore_permissions = True
	previous = frappe.flags.mute_messages
	frappe.flags.mute_messages = True
	try:
		la.insert()
		la.submit()
	except AttendanceAlreadyMarkedError:
		frappe.flags.mute_messages = previous
		frappe.throw(
			_("{0} was already marked present on one of these days, so it cannot be approved as leave. Shorten the dates or reject it.").format(doc.employee_name),
			title=_("Already Present"),
		)
	finally:
		frappe.flags.mute_messages = previous
	return la.name


def _cancel_leave_application(name):
	if frappe.db.get_value("Leave Application", name, "docstatus") == 1:
		la = frappe.get_doc("Leave Application", name)
		la.flags.ignore_permissions = True
		la.cancel()


# ------------------------------------------------------------------ serialisation
def _row(r, s=None):
	out = {k: r.get(k) for k in LIST_FIELDS}
	for k in ("from_date", "to_date", "decided_on", "creation"):
		out[k] = str(out[k]) if out[k] else None
	for k in ("from_time", "to_time"):
		out[k] = hhmm(to_minutes(out[k])) if out[k] else None
	out["informed"] = bool(cint(r.informed))
	if s is not None:
		out["can_decide"] = r.status == "Pending" and (not s.employee or s.employee.name != r.employee) and (s.is_hr or r.employee in (s.subordinates or []))
	return out


# ------------------------------------------------------------------ endpoints
@frappe.whitelist(methods=["GET"])
def get_day_sessions(date, employee=None):
	"""The caller's (or, for HR, any employee's) shift sessions on a date."""
	if employee:
		perm.require_hr()
	else:
		employee = perm.require_employee().name
	holiday, segs = sessions_on(employee, date)
	return {"date": str(getdate(date)), "holiday": holiday, "sessions": [_session_json(s) for s in segs]}


@frappe.whitelist(methods=["GET"])
def get_my_requests(status=None, limit=50):
	emp = perm.require_employee()
	filters = {"employee": emp.name}
	if status:
		filters["status"] = status
	rows = frappe.get_all(DOCTYPE, filters=filters, fields=LIST_FIELDS, order_by="from_date desc, creation desc", limit=min(cint(limit) or 50, 200), ignore_permissions=True)
	return {"rows": [_row(r) for r in rows], "rules_from": str(penalties.rules_from() or "") or None}


@frappe.whitelist(methods=["POST"])
def create_request(permission_type, from_date, reason, to_date=None, from_time=None, to_time=None, employee=None, informed=None, session=None):
	"""Raise a request for yourself; HR may record one for any employee (approved straight away).

	session: the shift session's label from get_day_sessions. For Leave it means only that
	session is taken off on from_date; for time permissions it pins the session the times are in.
	"""
	me = perm.get_employee_for_user()
	on_behalf = bool(employee) and (not me or employee != me.name)
	if on_behalf:
		perm.require_hr()
	else:
		employee = perm.require_employee().name

	doc = frappe.new_doc(DOCTYPE)
	doc.update(
		{
			"employee": employee,
			"permission_type": permission_type,
			"from_date": from_date,
			"to_date": to_date or None,
			"from_time": from_time or None,
			"to_time": to_time or None,
			"session": session or None,
			"reason": reason,
			"status": "Pending",
		}
	)
	if on_behalf:
		doc.flags.informed = cint(informed) if informed is not None else 1
	else:
		doc.flags.self_service = True
	doc.flags.ignore_permissions = True
	doc.insert()
	if on_behalf:
		doc.status = "Approved"
		doc.save(ignore_permissions=True)
	return _row(doc)


@frappe.whitelist(methods=["POST"])
def cancel_request(name):
	doc = frappe.get_doc(DOCTYPE, name)
	me = perm.get_employee_for_user()
	own = bool(me) and me.name == doc.employee
	if doc.status == "Pending" and own:
		pass
	elif doc.status in OPEN and perm.is_hr():
		pass
	elif own and doc.status == "Approved":
		frappe.throw(_("This request is already approved. Ask HR to cancel it."), title=_("Already Approved"))
	else:
		frappe.throw(_("You cannot cancel this request."), frappe.PermissionError)
	doc.status = "Cancelled"
	doc.save(ignore_permissions=True)
	return _row(doc)


@frappe.whitelist(methods=["GET"])
def get_approvals(status="Pending", limit=100):
	"""Requests the caller may decide: their team's (managers) or everyone's (HR)."""
	s = perm.scope()
	if not (s.is_hr or s.subordinates):
		frappe.throw(_("Only HR, the Managing Director, Senior Manager or Manager can see approvals."), frappe.PermissionError)
	filters = {}
	if status:
		filters["status"] = status
	if not s.is_hr:
		filters["employee"] = ["in", s.subordinates]
	rows = frappe.get_all(DOCTYPE, filters=filters, fields=LIST_FIELDS, order_by="from_date asc, creation asc" if status == "Pending" else "decided_on desc, creation desc", limit=min(cint(limit) or 100, 300), ignore_permissions=True)
	pending = frappe.db.count(DOCTYPE, {**({} if s.is_hr else {"employee": ["in", s.subordinates]}), "status": "Pending"})
	return {"rows": [_row(r, s) for r in rows], "pending": pending}


@frappe.whitelist(methods=["POST"])
def decide(name, action, remarks=None, confirmed=None):
	if action not in ("approve", "reject"):
		frappe.throw(_("Choose approve or reject."))
	if action == "approve" and not cint(confirmed):
		frappe.throw(_("Confirm that you have asked permission from the Manager and Senior Manager before approving."), title=_("Confirmation Needed"))
	doc = frappe.get_doc(DOCTYPE, name)
	if doc.status != "Pending":
		frappe.throw(_("This request is already {0}.").format(_(doc.status).lower()), title=_("Already Decided"))
	_assert_can_decide(doc)
	if action == "reject" and not (remarks or "").strip():
		frappe.throw(_("Say why it is rejected, so {0} knows.").format(doc.employee_name), title=_("Reason Needed"))
	doc.status = "Approved" if action == "approve" else "Rejected"
	doc.approver_remarks = (remarks or "").strip() or None
	doc.save(ignore_permissions=True)
	return _row(doc, perm.scope())


@frappe.whitelist(methods=["GET"])
def get_my_summary(month=None):
	"""This month's absences and missed minutes as payroll will count them (up to yesterday)."""
	emp = perm.require_employee()
	start = penalties.rules_from()
	ref = getdate(f"{month}-01") if month else getdate(today()).replace(day=1)
	end = (ref.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
	if not start:
		return {"active": False, "rules_from": None, "month": str(ref)[:7], "days": [], "totals": None}
	days = penalties.evaluate([emp.name], ref, end).get(emp.name, [])
	t = penalties.summarize(days)
	return {
		"active": True,
		"rules_from": str(start),
		"month": str(ref)[:7],
		"totals": {
			"absent_days": t.absent_days,
			"permitted_minutes": t.permitted_minutes,
			"unpermitted_minutes": t.unpermitted_minutes,
			"no_class_minutes": t.no_class_minutes,
			"no_class_days": sum(1 for d in days if d.status == "no_class"),
		},
		"days": [
			{
				"date": d.date,
				"status": d.status,
				"absent_penalty": d.absent_penalty,
				"permitted": d.permitted,
				"unpermitted": d.unpermitted,
				"no_class": d.no_class,
				"note": d.note,
				"gaps": [
					{"kind": g.kind, "label": penalties.KIND_LABEL[g.kind], "start": hhmm(g.start), "end": hhmm(g.end), "minutes": g.minutes, "permitted": g.permitted, "unpermitted": g.unpermitted, "session": g.session}
					for g in d.gaps
				],
			}
			for d in days
			if d.absent_penalty or d.permitted or d.unpermitted or d.no_class or d.status in ("absent", "no_class")
		],
	}
