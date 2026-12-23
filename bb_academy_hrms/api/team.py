"""Reporting-manager and HR views.

HR and the approver designations (MD, Senior Manager, Manager) see everyone;
see utils/permissions.py.
Salary never appears here - see api/salary.py for that.
"""

from collections import defaultdict
from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import add_days, cint, date_diff, get_datetime, getdate, now_datetime, today

from bb_academy_hrms.api.attendance import late_minutes, shift_info
from bb_academy_hrms.api.history import parse_range
from bb_academy_hrms.api.shifts import _assignments, hhmm, sessions_of, to_minutes
from bb_academy_hrms.utils import permissions as perm
from bb_academy_hrms.utils.no_class import no_class_sessions
from bb_academy_hrms.utils.session_holiday import session_holidays

EMP_FIELDS = [
	"name",
	"employee_name",
	"designation",
	"department",
	"image",
	"holiday_list",
	"company",
	"date_of_joining",
	"reports_to",
	"default_shift",
]


def _scoped_employees(s, extra_filters=None, fields=None):
	filters = {"status": "Active"}
	if s.hidden:
		filters["name"] = ["not in", s.hidden]
	if s.employees is not None:
		# a manager's view is about their team, not themself
		team = s.subordinates
		if not team:
			return []
		filters["name"] = ["in", team]
	filters.update(extra_filters or {})
	return frappe.get_all(
		"Employee",
		filters=filters,
		fields=fields or EMP_FIELDS,
		order_by="employee_name asc",
		ignore_permissions=True,
	)


def _holiday_dates(employees, from_date, to_date):
	"""{employee: {date: description}} honouring each employee's own holiday list."""
	from bb_academy_hrms.api.holidays import holiday_list_for, linked_lists

	by_list = defaultdict(list)
	for e in employees:
		by_list[e.holiday_list or holiday_list_for(e.name)].append(e.name)
	out = {}
	for hl, names in by_list.items():
		dates = {}
		if hl:
			for h in frappe.get_all(
				"Holiday",
				filters={"parent": ["in", linked_lists(hl)], "holiday_date": ["between", [from_date, to_date]]},
				fields=["holiday_date", "description"],
				ignore_permissions=True,
			):
				dates[h.holiday_date] = frappe.utils.strip_html(h.description or "").strip()
		for n in names:
			out[n] = dates
	return out


# A day is split into sessions by when a shift starts; split-shift staff (a morning and an
# evening class, say) get a present/absent verdict per session, not just one for the day.
SESSIONS = (("morning", "Morning"), ("afternoon", "Afternoon"), ("evening", "Evening"))
# when someone has several shifts in one session, the first status here that any of them has wins
SESSION_VERDICT_ORDER = ("present", "upcoming", "absent", "no_class", "off")


def session_of(start):
	"""Session key for a shift starting `start` minutes after midnight."""
	h = start // 60
	if 4 <= h < 12:
		return "morning"
	if 12 <= h < 16:
		return "afternoon"
	return "evening"  # evening and overnight shifts


def _shift_lookup(employees):
	"""date -> {employee: [shift type dict]} in force that day: Shift Assignments, else the default shift.

	Loads shift types and assignments once, so a month of days costs two queries.
	"""
	types = {
		t.name: t
		for t in frappe.get_all(
			"Shift Type",
			fields=[
				"name",
				"start_time",
				"end_time",
				"begin_check_in_before_shift_start_time as early",
				"allow_check_out_after_shift_end_time as late",
			],
			ignore_permissions=True,
		)
	}
	assignments = [a for a in _assignments([e.name for e in employees], include_past=True) if a.shift_type in types]

	def on(date):
		date = getdate(date)
		out = defaultdict(list)
		for a in assignments:
			if getdate(a.start_date) <= date and (not a.end_date or getdate(a.end_date) >= date):
				if types[a.shift_type] not in out[a.employee]:
					out[a.employee].append(types[a.shift_type])
		for e in employees:
			if not out.get(e.name) and e.get("default_shift") in types:
				out[e.name].append(types[e.default_shift])
		return out

	return on


def _shifts_on(employees, date):
	return _shift_lookup(employees)(date)


def session_summary(rows):
	"""Per-session present/absent day counts over rows carrying "sessions", plus partial days."""
	out = {k: {"session": k, "label": label, "present": 0, "absent": 0, "off": 0, "upcoming": 0, "no_class": 0} for k, label in SESSIONS}
	partial = 0
	for r in rows:
		for k in out:
			st = {s["status"] for s in r["sessions"] if s["session"] == k}
			verdict = next((v for v in SESSION_VERDICT_ORDER if v in st), None)
			if verdict:
				out[k][verdict] += 1
		partial += _is_partial(r)
	return {"sessions": [v for v in out.values() if v["present"] + v["absent"] + v["off"] + v["upcoming"] + v["no_class"]], "partial": partial}


def _worked_spans(logs, until):
	"""IN->OUT spans of one day's punches; an IN with no OUT runs to `until` (or is a moment)."""
	spans, open_since = [], None
	for l in logs:
		t = get_datetime(l.time)
		if l.log_type == "IN":
			open_since = open_since or t
		elif l.log_type == "OUT":
			spans.append((open_since or t, t))
			open_since = None
	if open_since:
		spans.append((open_since, max(open_since, until) if until else open_since))
	return spans


def _sessions(shifts, logs, date, off, now, no_class=frozenset(), half_off=frozenset()):
	"""Per-shift attendance for one employee and day, earliest shift first.

	present: checked in (IN->OUT span) at some point between the check-in window opening and the shift end,
	upcoming: today and the shift has not started yet, off: leave, holiday or a session holiday
	(`half_off`: session keys, e.g. the morning of Thaipoosam for full-time staff),
	no_class: HR told them there is no class in that session (`no_class`: session keys), else absent.
	"""
	day = get_datetime(f"{getdate(date)} 00:00:00")
	is_today = getdate(date) == getdate(now)
	spans = _worked_spans(logs, now if is_today else None)
	out = []
	# a split shift ("6:15 AM - 7:45 AM & 4:30 PM - 9:30 PM") gives one verdict per session
	parts = sorted(
		((seg, st) for st in shifts for seg in sessions_of(st.name, to_minutes(st.start_time), to_minutes(st.end_time))),
		key=lambda p: p[0],
	)
	for (start, end), st in parts:
		begin = day + timedelta(minutes=start - cint(st.early if st.early is not None else 60))
		shift_start, shift_end = day + timedelta(minutes=start), day + timedelta(minutes=end)
		if off or session_of(start) in half_off:
			status = "off"
		elif session_of(start) in no_class:
			status = "no_class"
		elif any(a < shift_end and b >= begin for a, b in spans):
			status = "present"
		elif is_today and now < shift_start:
			status = "upcoming"
		else:
			status = "absent"
		first_in = next(
			(t for t in (get_datetime(l.time) for l in logs if l.log_type == "IN") if begin <= t < shift_end), None
		)
		out.append(
			{
				"session": session_of(start),
				"shift_type": st.name,
				"start": hhmm(start),
				"end": hhmm(end),
				"status": status,
				"first_in": str(first_in) if first_in else None,
			}
		)
	return out


def _day_rows(employees, date):
	names = [e.name for e in employees]
	if not names:
		return []
	att = {
		a.employee: a
		for a in frappe.get_all(
			"Attendance",
			filters={"employee": ["in", names], "attendance_date": date, "docstatus": 1},
			fields=["employee", "name", "status", "working_hours", "leave_type"],
			ignore_permissions=True,
		)
	}
	logs = defaultdict(list)
	for l in frappe.get_all(
		"Employee Checkin",
		filters={
			"employee": ["in", names],
			"time": ["between", [f"{date} 00:00:00", f"{date} 23:59:59.999999"]],
		},
		fields=["employee", "log_type", "time", "bbhr_office_location"],
		order_by="time asc",
		ignore_permissions=True,
	):
		logs[l.employee].append(l)
	hols = _holiday_dates(employees, date, date)
	is_today = getdate(date) == getdate(today())
	shifts = _shifts_on(employees, date)
	no_class = no_class_sessions(names, date, date)
	half_off = session_holidays(names, date, date)
	now = now_datetime()

	rows = []
	for e in employees:
		a = att.get(e.name)
		ls = logs.get(e.name, [])
		holiday = hols.get(e.name, {}).get(getdate(date))
		if a:
			status = a.status
		elif ls:
			status = "Present"
		elif holiday is not None:
			status = "Holiday"
		else:
			status = "Not Marked"
		first_in = next((l.time for l in ls if l.log_type == "IN"), None)
		late = late_minutes(first_in, shift_info(e.name, first_in)) if first_in else 0
		off = status in ("On Leave", "Holiday")
		rows.append(
			{
				"employee": e.name,
				"employee_name": e.employee_name,
				"designation": e.designation,
				"department": e.department,
				"image": photo_url(e.name, e.image),
				"status": status,
				"holiday": holiday,
				"first_in": str(first_in) if first_in else None,
				"last_out": str(ls[-1].time) if ls and ls[-1].log_type == "OUT" else None,
				"currently_in": bool(is_today and ls and ls[-1].log_type == "IN"),
				"punches": len(ls),
				"location": ls[-1].bbhr_office_location if ls else None,
				"late_minutes": late,
				"working_hours": a.working_hours if a else None,
				"leave_type": a.leave_type if a else None,
				"sessions": _sessions(shifts.get(e.name, []), ls, date, off, now, no_class.get((e.name, getdate(date)), frozenset()), half_off.get((e.name, getdate(date)), frozenset())),
			}
		)
	return rows


def _summary(rows):
	def n(st):
		return sum(1 for r in rows if r["status"] == st)

	return {
		"total": len(rows),
		"present": n("Present") + n("Work From Home"),
		"half_day": n("Half Day"),
		"on_leave": n("On Leave"),
		"absent": n("Absent"),
		"holiday": n("Holiday"),
		"not_marked": n("Not Marked"),
		"currently_in": sum(1 for r in rows if r["currently_in"]),
		"late": sum(1 for r in rows if r["late_minutes"] > 0),
		# present in one session and absent in another (e.g. came for the morning, missed the evening)
		"partial": sum(1 for r in rows if _is_partial(r)),
	}


def _is_partial(row):
	seen = {s["status"] for s in row.get("sessions", [])}
	return "present" in seen and "absent" in seen


@frappe.whitelist(methods=["GET"])
def get_team_overview(date=None, department=None, status=None, search=None):
	"""Who is in on `date` across the caller's team (manager) or the whole company (HR)."""
	s = perm.require_team_access()
	date = getdate(date or today())
	if date > getdate(today()):
		frappe.throw(_("Pick today or an earlier date."))
	extra = {"department": department} if department else {}
	employees = _scoped_employees(s, extra)
	rows = _day_rows(employees, date)
	summary = _summary(rows)
	if search:
		q = search.strip().lower()
		rows = [r for r in rows if q in (r["employee_name"] or "").lower() or q in r["employee"].lower()]
	if status:
		rows = [
			r
			for r in rows
			if r["status"] == status
			or (status == "Late" and r["late_minutes"] > 0)
			or (status == "In Now" and r["currently_in"])
			or (status == "Partial" and _is_partial(r))
		]
	return {"date": str(date), "scope": "company" if s.is_hr else "team", "summary": summary, "rows": rows}


@frappe.whitelist(methods=["GET"])
def get_hr_overview(date=None):
	"""Company-wide numbers for HR: today, a 14-day trend, departments and setup gaps."""
	perm.require_hr()
	s = perm.scope()
	date = getdate(date or today())
	employees = _scoped_employees(s)
	rows = _day_rows(employees, date)

	start = add_days(date, -13)
	names = [e.name for e in employees]
	trend = {add_days(start, i): {"present": 0, "absent": 0, "on_leave": 0} for i in range(14)}
	if names:
		for a in frappe.get_all(
			"Attendance",
			filters={
				"employee": ["in", names],
				"docstatus": 1,
				"attendance_date": ["between", [start, date]],
			},
			fields=["attendance_date", "status"],
			ignore_permissions=True,
		):
			bucket = trend.get(a.attendance_date)
			if not bucket:
				continue
			key = {
				"Present": "present",
				"Work From Home": "present",
				"Half Day": "present",
				"Absent": "absent",
				"On Leave": "on_leave",
			}.get(a.status)
			if key:
				bucket[key] += 1

	departments = defaultdict(lambda: {"total": 0, "present": 0})
	for r in rows:
		d = departments[r["department"] or _("No Department")]
		d["total"] += 1
		if r["status"] in ("Present", "Work From Home", "Half Day"):
			d["present"] += 1

	from bb_academy_hrms.utils.settings import get_settings

	settings = get_settings()
	return {
		"date": str(date),
		"summary": _summary(rows),
		"trend": [{"date": str(k), **v} for k, v in sorted(trend.items())],
		"departments": sorted(
			({"department": k, **v} for k, v in departments.items()), key=lambda d: -d["total"]
		),
		"setup": {
			"employees_without_user": frappe.db.count(
				"Employee", {"status": "Active", "user_id": ["is", "not set"]}
			),
			"employees_without_manager": frappe.db.count(
				"Employee", {"status": "Active", "reports_to": ["is", "not set"]}
			),
			"office_locations": len(settings.office_locations),
			"geofence": bool(settings.enable_geofence),
			"require_photo": bool(settings.require_photo),
		},
	}


@frappe.whitelist(methods=["GET"])
def get_exceptions(from_date=None, to_date=None, kind=None):
	"""Attendance exceptions in the caller's scope: late arrival, missing check-out, unmarked working day."""
	s = perm.require_team_access()
	to_date = min(getdate(to_date or today()), getdate(today()))
	from_date, to_date = parse_range(from_date or add_days(to_date, -6), to_date, max_days=31)
	employees = _scoped_employees(s)
	names = [e.name for e in employees]
	if not names:
		return {"from_date": str(from_date), "to_date": str(to_date), "rows": [], "counts": {}}

	logs = defaultdict(list)
	for l in frappe.get_all(
		"Employee Checkin",
		filters={
			"employee": ["in", names],
			"time": ["between", [f"{from_date} 00:00:00", f"{to_date} 23:59:59.999999"]],
		},
		fields=["employee", "log_type", "time"],
		order_by="time asc",
		ignore_permissions=True,
	):
		logs[(l.employee, getdate(l.time))].append(l)
	att = {
		(a.employee, a.attendance_date): a.status
		for a in frappe.get_all(
			"Attendance",
			filters={
				"employee": ["in", names],
				"docstatus": 1,
				"attendance_date": ["between", [from_date, to_date]],
			},
			fields=["employee", "attendance_date", "status"],
			ignore_permissions=True,
		)
	}
	hols = _holiday_dates(employees, from_date, to_date)
	now = now_datetime()
	current_day = getdate(now)

	rows = []
	for e in employees:
		joined = getdate(e.date_of_joining) if e.date_of_joining else None
		for i in range(date_diff(to_date, from_date) + 1):
			day = add_days(from_date, i)
			if joined and day < joined:
				continue
			ls = logs.get((e.name, day), [])
			base = {
				"employee": e.name,
				"employee_name": e.employee_name,
				"department": e.department,
				"date": str(day),
			}
			if ls:
				first_in = next((l.time for l in ls if l.log_type == "IN"), None)
				late = late_minutes(first_in, shift_info(e.name, first_in)) if first_in else 0
				if late > 0:
					rows.append(
						dict(
							base,
							kind="Late Arrival",
							detail=_("{0} min late").format(late),
							time=str(first_in),
						)
					)
				if ls[-1].log_type == "IN" and day < current_day:
					rows.append(
						dict(
							base,
							kind="Missing Check-out",
							detail=_("Last punch was a check-in"),
							time=str(ls[-1].time),
						)
					)
			elif day < current_day and day not in hols.get(e.name, {}) and (e.name, day) not in att:
				rows.append(
					dict(
						base,
						kind="Not Marked",
						detail=_("No punch or attendance on a working day"),
						time=None,
					)
				)
			elif att.get((e.name, day)) == "Absent":
				rows.append(dict(base, kind="Absent", detail=_("Marked absent"), time=None))

	counts = defaultdict(int)
	for r in rows:
		counts[r["kind"]] += 1
	if kind:
		rows = [r for r in rows if r["kind"] == kind]
	rows.sort(key=lambda r: (r["date"], r["employee_name"] or ""), reverse=True)
	return {
		"from_date": str(from_date),
		"to_date": str(to_date),
		"rows": rows[:500],
		"counts": dict(counts),
		"truncated": len(rows) > 500,
	}


def photo_url(employee, image):
	"""Profile photos are uploaded as private files, which other employees may not open.
	Serve those through get_employee_photo instead; public URLs pass through unchanged."""
	if not image or not image.startswith("/private/"):
		return image or None
	from hashlib import md5
	from urllib.parse import quote

	version = md5(image.encode()).hexdigest()[:8]
	return f"/api/method/bb_academy_hrms.api.team.get_employee_photo?employee={quote(employee)}&v={version}"


@frappe.whitelist(methods=["GET"])
def get_employee_photo(employee):
	"""Stream an active employee's profile photo (Employee.image) to any staff member.

	Only the photo on the Employee record itself, which the directory and the company
	chart already show to everyone; never other attachments.
	"""
	_directory_scope()
	image = frappe.db.get_value("Employee", {"name": employee, "status": "Active"}, "image")
	file_name = image and frappe.db.get_value("File", {"file_url": image}, "name")
	if not file_name:
		frappe.throw(_("No photo for this employee."), frappe.DoesNotExistError)
	file = frappe.get_doc("File", file_name)
	frappe.local.response.filename = file.file_name
	frappe.local.response.filecontent = file.get_content()
	frappe.local.response.type = "download"
	frappe.local.response.display_content_as = "inline"


def _directory_scope():
	"""Every active employee (and HR) may browse the directory."""
	s = perm.scope()
	if not s.is_hr:
		perm.require_employee()
	return s


@frappe.whitelist(methods=["GET"])
def get_directory(search=None, department=None, page=1, page_length=30):
	"""Company-wide employee directory, open to every employee.

	Everyone sees name, designation, department, photo, manager and mobile number
	(so any employee can call a colleague). Only HR sees email and login details. `can_view_attendance` marks rows whose attendance
	the caller may open (own record, their reports, or anyone for HR).
	"""
	s = _directory_scope()
	fields = ["name", "employee_name", "designation", "department", "image", "reports_to", "date_of_joining", "cell_number"]
	if s.is_hr:
		fields += ["company_email", "user_id"]
	or_filters = None
	if search:
		like = f"%{search.strip()}%"
		or_filters = {"employee_name": ["like", like], "name": ["like", like], "designation": ["like", like]}

	filters = {"status": "Active"}
	if department:
		filters["department"] = department
	if s.hidden:
		filters["name"] = ["not in", s.hidden]

	page, page_length = max(cint(page), 1), min(max(cint(page_length), 1), 100)
	rows = frappe.get_all(
		"Employee",
		filters=filters,
		or_filters=or_filters,
		fields=fields,
		order_by="employee_name asc",
		start=(page - 1) * page_length,
		page_length=page_length,
		ignore_permissions=True,
	)
	total = len(
		frappe.get_all(
			"Employee", filters=filters, or_filters=or_filters, pluck="name", ignore_permissions=True
		)
	)
	managers = {r.reports_to for r in rows if r.reports_to}
	manager_names = (
		dict(
			frappe.get_all(
				"Employee",
				filters={"name": ["in", list(managers)]},
				fields=["name", "employee_name"],
				as_list=True,
				ignore_permissions=True,
			)
		)
		if managers
		else {}
	)
	own = s.employee.name if s.employee else None
	team = set(s.subordinates)
	for r in rows:
		r["reports_to_name"] = manager_names.get(r.reports_to)
		r["image"] = photo_url(r.name, r.image)
		r["can_view_attendance"] = bool(s.is_hr or r.name == own or r.name in team)
		if s.is_hr:
			r["has_login"] = bool(r.pop("user_id", None))
	return {
		"rows": rows,
		"total": total,
		"page": page,
		"page_length": page_length,
		"is_hr": s.is_hr,
		"can_view_salaries": perm.can_view_all_salaries(),
	}


@frappe.whitelist(methods=["GET"])
def get_directory_departments():
	_directory_scope()
	return sorted(
		set(
			frappe.get_all(
				"Employee",
				filters={"status": "Active", "department": ["is", "set"]},
				pluck="department",
				ignore_permissions=True,
			)
		)
	)


@frappe.whitelist(methods=["GET"])
def get_departments():
	s = perm.require_team_access()
	filters = {"status": "Active", "department": ["is", "set"]}
	if not s.is_hr:
		filters["name"] = ["in", s.subordinates or [""]]
	return sorted(
		{d for d in frappe.get_all("Employee", filters=filters, pluck="department", ignore_permissions=True)}
	)


@frappe.whitelist(methods=["GET"])
def get_hierarchy():
	"""Company org chart, open to every employee.

	Built from the Hierarchy fields on Employee (bbhr_hierarchy_*), not reports_to,
	which is not maintained for this. Only name, title, designation and photo are
	returned (no attendance), so the Managing Director appears at the top for
	everyone. A parent who is not active is dropped: the employee becomes a root.
	"""
	_directory_scope()
	rows = frappe.get_all(
		"Employee",
		filters={"status": "Active"},
		fields=[
			"name",
			"employee_name",
			"designation",
			"image",
			"bbhr_hierarchy_parent as parent",
			"bbhr_hierarchy_title as title",
			"bbhr_hierarchy_group as group_name",
			"bbhr_hierarchy_order as sort_order",
		],
		order_by="employee_name asc",
		ignore_permissions=True,
	)
	active = {r.name for r in rows}
	for r in rows:
		r["employee_name"] = (r.employee_name or "").strip()
		r["image"] = photo_url(r.name, r.image)
		r["title"] = (r.title or "").strip() or None
		r["group_name"] = (r.group_name or "").strip() or None
		r["sort_order"] = cint(r.sort_order) or None
		if r.parent not in active or r.parent == r.name:
			r["parent"] = None
	return rows


@frappe.whitelist(methods=["GET"])
def get_employee_profile(employee):
	"""One active employee's staff card, opened from the directory.

	Every staff member sees the work details the directory already shows (designation,
	department, branch, joining date, place in the company hierarchy, mobile number).
	Personal details (email, birthday, address, emergency contact, login) are added
	only for HR and for the employee themself. Salary is never included.
	"""
	s = _directory_scope()
	if employee in s.hidden or not frappe.db.exists("Employee", {"name": employee, "status": "Active"}):
		frappe.throw(_("Employee not found."), frappe.DoesNotExistError)

	own = s.employee.name if s.employee else None
	full = bool(s.is_hr or employee == own)
	fields = [
		"name",
		"employee_name",
		"designation",
		"department",
		"branch",
		"company",
		"image",
		"date_of_joining",
		"cell_number",
		"bbhr_hierarchy_parent",
		"bbhr_hierarchy_title",
		"bbhr_hierarchy_group",
	]
	if full:
		fields += [
			"employment_type",
			"grade",
			"gender",
			"date_of_birth",
			"blood_group",
			"company_email",
			"personal_email",
			"current_address",
			"person_to_be_contacted",
			"emergency_phone_number",
			"relation",
			"user_id",
		]
	e = frappe.db.get_value("Employee", employee, fields, as_dict=True)

	def brief(name):
		r = frappe.db.get_value(
			"Employee", name, ["name", "employee_name", "designation", "image"], as_dict=True
		)
		r["image"] = photo_url(r.name, r.image)
		return r

	parent = e.pop("bbhr_hierarchy_parent", None)
	manager = None
	if parent and parent != e.name and parent not in s.hidden and frappe.db.get_value("Employee", parent, "status") == "Active":
		manager = brief(parent)
	reports = frappe.get_all(
		"Employee",
		filters={
			"status": "Active",
			"bbhr_hierarchy_parent": e.name,
			"name": ["not in", [e.name, *s.hidden]],
		},
		fields=["name", "employee_name", "designation", "image"],
		order_by="employee_name asc",
		ignore_permissions=True,
	)
	for r in reports:
		r["image"] = photo_url(r.name, r.image)

	e["image"] = photo_url(e.name, e.image)
	e["hierarchy_title"] = (e.pop("bbhr_hierarchy_title", None) or "").strip() or None
	e["hierarchy_group"] = (e.pop("bbhr_hierarchy_group", None) or "").strip() or None
	for k in ("date_of_joining", "date_of_birth"):
		if e.get(k):
			e[k] = str(e[k])
	if full:
		e["has_login"] = bool(e.pop("user_id", None))
	return {
		"employee": e,
		"manager": manager,
		"reports": reports,
		"is_self": employee == own,
		"full": full,
		"is_hr": s.is_hr,
		"can_view_salary": bool(employee == own or perm.can_view_all_salaries()),
		"can_view_attendance": bool(s.is_hr or employee == own or employee in set(s.subordinates)),
	}
