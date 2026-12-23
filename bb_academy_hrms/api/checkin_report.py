"""Session check-in report and manual check-ins.

For a day, groups every active employee who has a shift into the Morning / Afternoon /
Evening sessions (by shift start, see team.session_of) and says who has checked in, who
has not, whose session has not started yet and who is off (leave / holiday).

Who may use it
  * view:  the Managing Director (designation), HR Manager, System Manager, Administrator
  * mark:  HR Manager, System Manager, Administrator - add a missed check-in (and
           optionally the check-out) at a time they choose. The punch is labelled as a
           manual entry and a comment on it records who added it and why.

No Class (`mark_no_class` / `clear_no_class`, same roles as mark): HR has phoned a teacher
that a session has no class. The session shows as "No class" and payroll treats it as unpaid
without any penalty (utils/no_class.py, utils/penalties.py).

Biometric registration (`get_biometric_unregistered`, same viewers as the report) lists
active employees who have never punched on a biometric machine. Every active employee is
sent to the terminals as a user automatically, but the server never learns whether a
fingerprint or face was enrolled, so a first biometric punch is what proves it.

Incomplete details (`get_incomplete_profiles`, same viewers) lists active employees whose
record still lacks details HR has to collect from them (PROFILE_FIELDS). Someone drops off
the list as soon as every one of those fields is filled in.
"""

import frappe
from frappe import _
from frappe.utils import add_days, get_datetime, getdate, now_datetime, today

from bb_academy_hrms.api.shifts import TIME_RE
from bb_academy_hrms.api.team import SESSION_VERDICT_ORDER, SESSIONS, _day_rows, photo_url
from bb_academy_hrms.utils import permissions as perm
from bb_academy_hrms.utils.checkin_source import SOURCES, source_of
from bb_academy_hrms.utils.no_class import SESSION_KEYS, SESSION_NAMES

VIEW_ROLES = ("HR Manager", "System Manager")
MARK_ROLES = ("HR Manager", "System Manager")
MD_DESIGNATIONS = perm.PRIVATE_DESIGNATIONS
MANUAL_DEVICE = "BB HR · Manual entry"
MAX_REASON = 500
NO_CLASS_DAYS_AHEAD = 31
BUCKETS = ("checked_in", "not_checked_in", "upcoming", "no_class", "off")
# Employee fields HR collects from the employee, in the order they are shown.
# Fields no one has filled in yet (blood group, PAN, marital status) are left out on purpose,
# otherwise every employee would stay on the list; add them here once HR starts collecting them.
PROFILE_FIELDS = (
	("image", "Photo"),
	("cell_number", "Mobile"),
	("personal_email", "Personal email"),
	("current_address", "Address"),
	("person_to_be_contacted", "Emergency contact"),
	("emergency_phone_number", "Emergency phone"),
	("bank_name", "Bank name"),
	("bank_ac_no", "Account no."),
	("ifsc_code", "IFSC"),
)


def _has_role(user, roles):
	return user == "Administrator" or bool(set(frappe.get_roles(user)) & set(roles))


def can_mark(user=None):
	return _has_role(user or frappe.session.user, MARK_ROLES)


def can_view(user=None):
	user = user or frappe.session.user
	if _has_role(user, VIEW_ROLES):
		return True
	emp = perm.get_employee_for_user(user)
	return bool(emp and emp.status == "Active" and emp.designation in MD_DESIGNATIONS)


def _require_view():
	if not can_view():
		frappe.throw(_("This report is for the Managing Director and HR Manager."), frappe.PermissionError)


def _employees(user=None):
	hidden = perm.hidden_employees(user)
	filters = {"status": "Active"}
	if hidden:
		filters["name"] = ["not in", hidden]
	return frappe.get_all(
		"Employee",
		filters=filters,
		fields=[
			"name",
			"employee_name",
			"designation",
			"department",
			"image",
			"holiday_list",
			"company",
			"default_shift",
			"date_of_joining",
			"attendance_device_id",
		],
		order_by="employee_name asc",
		ignore_permissions=True,
	)


@frappe.whitelist(methods=["GET"])
def get_session_report(date=None):
	_require_view()
	date = getdate(date or today())
	if date > getdate(today()):
		frappe.throw(_("Pick today or an earlier date."))

	employees = _employees()
	rows = _day_rows(employees, date)
	ins = _ins_with_source([e.name for e in employees], date)
	called_off = _no_class_notes([e.name for e in employees], date)
	groups = {k: {"session": k, "label": label, **{b: [] for b in BUCKETS}, "by_source": {s: 0 for s in SOURCES}} for k, label in SESSIONS}
	no_shift = 0
	for r in rows:
		if not r["sessions"]:
			no_shift += 1
			continue
		for key in groups:
			mine = [s for s in r["sessions"] if s["session"] == key]
			if not mine:
				continue
			statuses = {s["status"] for s in mine}
			verdict = next(v for v in SESSION_VERDICT_ORDER if v in statuses)
			bucket = {"present": "checked_in", "absent": "not_checked_in"}.get(verdict, verdict)
			first_in = next((s["first_in"] for s in mine if s["first_in"]), None)
			source = _source_for(ins.get(r["employee"], []), first_in, mine[0]["start"]) if bucket == "checked_in" else None
			if source in SOURCES:
				groups[key]["by_source"][source] += 1
			groups[key][bucket].append(
				{
					"employee": r["employee"],
					"employee_name": r["employee_name"],
					"designation": r["designation"],
					"department": r["department"],
					"image": r["image"],
					"shifts": [{"start": s["start"], "end": s["end"], "shift_type": s["shift_type"]} for s in mine],
					"first_in": first_in,
					"source": source,
					"day_status": r["status"],
					"leave_type": r["leave_type"],
					"holiday": r["holiday"],
					"no_class": called_off.get((r["employee"], key)) if bucket == "no_class" else None,
				}
			)

	return {
		"date": str(date),
		"can_mark": can_mark(),
		"sessions": [g for g in groups.values() if any(g[b] for b in BUCKETS)],
		"no_shift": no_shift,
	}


def _no_class_notes(names, date):
	"""{(employee, session key): {"reason", "marked_by"}} of the day's No Class entries."""
	out = {}
	if not names:
		return out
	for r in frappe.get_all(
		"BB HR No Class",
		filters={"employee": ["in", names], "date": date},
		fields=["employee", "session", "reason", "marked_by"],
		ignore_permissions=True,
	):
		who = frappe.db.get_value("User", r.marked_by, "full_name") if r.marked_by else None
		out[(r.employee, SESSION_KEYS.get(r.session))] = {"reason": r.reason, "marked_by": who or r.marked_by}
	return out


def _no_class_target(employee, date, session):
	"""Checks shared by mark / clear: HR role, visible active employee, a known session, a sane date."""
	if not can_mark():
		frappe.throw(_("Only HR Manager can mark No Class."), frappe.PermissionError)
	if not employee or not frappe.db.exists("Employee", employee):
		frappe.throw(_("Employee not found."), frappe.DoesNotExistError)
	if employee in perm.hidden_employees():
		frappe.throw(_("You are not allowed to change this employee's attendance."), frappe.PermissionError)
	if session not in SESSION_NAMES:
		frappe.throw(_("Pick Morning, Afternoon or Evening."))
	date = getdate(date)
	if date > getdate(add_days(today(), NO_CLASS_DAYS_AHEAD)):
		frappe.throw(_("No Class can be marked at most {0} days ahead.").format(NO_CLASS_DAYS_AHEAD))
	return date, SESSION_NAMES[session]


@frappe.whitelist(methods=["POST"])
def mark_no_class(employee, date, session, reason=None):
	"""HR told the teacher there is no class in `session` (morning / afternoon / evening) on `date`.

	The session stops counting as missed: it is unpaid but carries no penalty."""
	date, label = _no_class_target(employee, date, session)
	emp = frappe.db.get_value("Employee", employee, ["employee_name", "status"], as_dict=True)
	if emp.status != "Active":
		frappe.throw(_("{0} is not an active employee.").format(emp.employee_name))

	from bb_academy_hrms.api.team import _shifts_on, session_of
	from bb_academy_hrms.api.shifts import sessions_of, to_minutes

	shifts = _shifts_on([frappe._dict(name=employee, default_shift=frappe.db.get_value("Employee", employee, "default_shift"))], date).get(employee, [])
	has_session = any(
		session_of(a) == session for st in shifts for a, _b in sessions_of(st.name, to_minutes(st.start_time), to_minutes(st.end_time))
	)
	if not has_session:
		frappe.throw(_("{0} has no {1} shift on {2}.").format(emp.employee_name, label.lower(), frappe.format(date, "Date")))
	if frappe.db.exists("BB HR No Class", {"employee": employee, "date": date, "session": label}):
		return {"ok": True, "message": _("{0} is already marked No Class for the {1} session.").format(emp.employee_name, label.lower())}

	doc = frappe.new_doc("BB HR No Class")
	doc.employee = employee
	doc.date = date
	doc.session = label
	doc.reason = (reason or "").strip()[:MAX_REASON] or None
	doc.marked_by = frappe.session.user
	doc.flags.ignore_permissions = True
	doc.insert()
	return {"ok": True, "name": doc.name, "message": _("{0}: no class in the {1} session").format(emp.employee_name, label.lower())}


@frappe.whitelist(methods=["POST"])
def clear_no_class(employee, date, session):
	"""Undo mark_no_class: the session is expected again (and judged as usual)."""
	date, label = _no_class_target(employee, date, session)
	names = frappe.get_all("BB HR No Class", filters={"employee": employee, "date": date, "session": label}, pluck="name", ignore_permissions=True)
	for name in names:
		frappe.delete_doc("BB HR No Class", name, ignore_permissions=True)
	who = frappe.db.get_value("Employee", employee, "employee_name")
	return {"ok": True, "message": _("{0}: {1} session is expected again").format(who, label.lower())}


def _ins_with_source(names, date):
	"""{employee: [(time, source)]} for the day's IN punches, earliest first."""
	out = {}
	if not names:
		return out
	for l in frappe.get_all(
		"Employee Checkin",
		filters={
			"employee": ["in", names],
			"log_type": "IN",
			"time": ["between", [f"{date} 00:00:00", f"{date} 23:59:59.999999"]],
		},
		fields=["employee", "time", "bbhr_source", "device_id"],
		order_by="time asc",
		ignore_permissions=True,
	):
		out.setdefault(l.employee, []).append((get_datetime(l.time), l.bbhr_source or source_of(l.device_id)))
	return out


def _source_for(ins, first_in, session_start):
	"""Source of the IN that counts for the session: its first IN, else the open IN carried in from earlier."""
	if first_in:
		at = get_datetime(first_in)
		return next((src for t, src in ins if t == at), None)
	start = get_datetime(f"{ins[0][0].date()} {session_start}:00") if ins else None
	earlier = [src for t, src in ins if start and t <= start]
	return earlier[-1] if earlier else None


def _at(date, value, label):
	if not value or not TIME_RE.match(str(value)):
		frappe.throw(_("Enter a valid {0} time.").format(label))
	return get_datetime(f"{date} {str(value)[:5]}:00")


@frappe.whitelist(methods=["GET"])
def get_biometric_unregistered():
	"""Active employees with no biometric punch yet, for HR / the MD to chase up."""
	_require_view()
	employees = _employees()
	if not frappe.db.exists("BB HR Biometric Device", {"enabled": 1}):
		return {"device": False, "total": len(employees), "registered": 0, "employees": []}

	names = [e.name for e in employees]
	counts = {}
	if names:
		for row in frappe.db.sql(
			"""select employee, bbhr_source, count(*) n, max(time) last
			from `tabEmployee Checkin` where employee in %s group by employee, bbhr_source""",
			(tuple(names),),
			as_dict=True,
		):
			counts.setdefault(row.employee, {})[row.bbhr_source or ""] = row

	# phone numbers are HR-only, as in the directory (team.py)
	phones = (
		dict(frappe.get_all("Employee", filters={"name": ["in", names]}, fields=["name", "cell_number"], as_list=True, ignore_permissions=True))
		if names and perm.is_hr()
		else {}
	)

	pending = []
	for e in employees:
		by_source = counts.get(e.name, {})
		if "Biometric" in by_source:
			continue
		mobile = by_source.get("Mobile")
		pending.append(
			{
				"employee": e.name,
				"employee_name": e.employee_name,
				"designation": e.designation,
				"department": e.department,
				"image": photo_url(e.name, e.image),
				"device_id": e.attendance_device_id,
				"date_of_joining": e.date_of_joining,
				"cell_number": phones.get(e.name),
				"mobile_checkins": mobile.n if mobile else 0,
				"last_checkin": max((r.last for r in by_source.values()), default=None),
			}
		)
	return {
		"device": True,
		"total": len(employees),
		"registered": len(employees) - len(pending),
		"employees": pending,
	}


@frappe.whitelist(methods=["GET"])
def get_incomplete_profiles():
	"""Active employees whose details are not fully collected yet, and which ones are missing."""
	_require_view()
	employees = _employees()
	names = [e.name for e in employees]
	fields = [f for f, _label in PROFILE_FIELDS]
	# read past Employee permissions: the MD may not read bank fields, but only learns which are blank
	rows = (
		{
			r.name: r
			for r in frappe.get_all(
				"Employee", filters={"name": ["in", names]}, fields=["name", *fields], ignore_permissions=True
			)
		}
		if names
		else {}
	)
	show_phone = perm.is_hr()

	pending = []
	for e in employees:
		row = rows.get(e.name) or {}
		missing = [label for f, label in PROFILE_FIELDS if not str(row.get(f) or "").strip()]
		if not missing:
			continue
		pending.append(
			{
				"employee": e.name,
				"employee_name": e.employee_name,
				"designation": e.designation,
				"image": photo_url(e.name, e.image),
				"cell_number": row.get("cell_number") if show_phone else None,
				"missing": missing,
			}
		)
	pending.sort(key=lambda p: (-len(p["missing"]), (p["employee_name"] or "").lower()))
	return {
		"total": len(employees),
		"complete": len(employees) - len(pending),
		"fields": [label for _f, label in PROFILE_FIELDS],
		"employees": pending,
	}


@frappe.whitelist(methods=["POST"])
def create_manual_checkin(employee, date, in_time, out_time=None, reason=None):
	"""Add a check-in (and optionally a check-out) for `employee` on `date` at the given times."""
	if not can_mark():
		frappe.throw(_("Only HR Manager can add a check-in manually."), frappe.PermissionError)
	if not employee or not frappe.db.exists("Employee", employee):
		frappe.throw(_("Employee not found."), frappe.DoesNotExistError)
	if employee in perm.hidden_employees():
		frappe.throw(_("You are not allowed to change this employee's attendance."), frappe.PermissionError)
	emp = frappe.db.get_value(
		"Employee", employee, ["name", "employee_name", "company", "department", "status"], as_dict=True
	)
	if emp.status != "Active":
		frappe.throw(_("{0} is not an active employee.").format(emp.employee_name))

	date = getdate(date)
	now = now_datetime()
	in_at = _at(date, in_time, _("check-in"))
	out_at = _at(date, out_time, _("check-out")) if out_time else None
	if in_at > now or (out_at and out_at > now):
		frappe.throw(_("The time can't be in the future."))
	if out_at and out_at <= in_at:
		frappe.throw(_("Check-out must be after check-in."))
	reason = (reason or "").strip()[:MAX_REASON]

	from bb_academy_hrms.api.attendance import _sync_attendance, day_logs

	# same lock as a self punch, so the two can't interleave
	frappe.db.sql("select name from `tabEmployee` where name=%s for update", emp.name)
	logs = day_logs(emp.name, date)

	new = [frappe._dict(log_type="IN", time=in_at)]
	if out_at:
		new.append(frappe._dict(log_type="OUT", time=out_at))
	for n in new:
		clash = next((l for l in logs if abs((get_datetime(l.time) - n.time).total_seconds()) < 60), None)
		if clash:
			frappe.throw(
				_("There is already a {0} at {1}. Pick a different time.").format(
					_("check-in") if clash.log_type == "IN" else _("check-out"), get_datetime(clash.time).strftime("%I:%M %p")
				)
			)

	merged = sorted([*logs, *new], key=lambda l: get_datetime(l.time))
	for a, b in zip(merged, merged[1:]):
		if a.log_type == b.log_type:
			hint = (
				_("Add the check-out time too.")
				if not out_at
				else _("Check the times against the punches already recorded that day.")
			)
			frappe.throw(
				_("That would put two {0}s in a row ({1} and {2}). {3}").format(
					a.log_type,
					get_datetime(a.time).strftime("%I:%M %p"),
					get_datetime(b.time).strftime("%I:%M %p"),
					hint,
				),
				title=_("Punches Out of Order"),
			)
	if merged[0].log_type != "IN":
		frappe.throw(_("The day's first punch must be a check-in."), title=_("Punches Out of Order"))

	user = frappe.session.user
	who = frappe.db.get_value("User", user, "full_name") or user
	created = []
	for n in new:
		doc = frappe.new_doc("Employee Checkin")
		doc.employee = emp.name
		doc.log_type = n.log_type
		doc.time = n.time
		doc.device_id = MANUAL_DEVICE
		doc.bbhr_source = "Manual"
		doc.flags.ignore_permissions = True
		doc.insert()
		doc.add_comment(
			"Comment",
			_("Added manually by {0}.").format(who) + (" " + _("Reason: {0}").format(reason) if reason else ""),
		)
		n.name = doc.name
		n.shift = doc.shift
		created.append(doc.name)

	from bb_academy_hrms.utils.settings import get_settings

	attendance, warning = None, None
	if get_settings().create_attendance:
		all_logs = sorted(day_logs(emp.name, date), key=lambda l: get_datetime(l.time))
		attendance, warning = _sync_attendance(emp, date, all_logs, created[0])
		if len(created) > 1 and attendance:
			frappe.db.set_value("Employee Checkin", created[1], "attendance", attendance, update_modified=False)
		status = attendance and frappe.db.get_value("Attendance", attendance, "status")
		if status and status not in ("Present", "Half Day", "Work From Home"):
			warning = _("The punch is saved, but this day's attendance is marked {0}. Change it in Desk if needed.").format(
				status
			)

	label = in_at.strftime("%I:%M %p") + (" – " + out_at.strftime("%I:%M %p") if out_at else "")
	return {
		"ok": True,
		"checkins": created,
		"attendance": attendance,
		"warning": warning,
		"message": _("Check-in added for {0} at {1}").format(emp.employee_name, label),
	}
