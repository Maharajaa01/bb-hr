"""Shift planner (HR only): shift timings and who works them.

A "shift" is an HRMS Shift Type (start/end time); an allocation is a submitted
Shift Assignment (employee + shift type + date range). An employee may hold several
shifts at once (a morning and an evening class, say) as long as their timings never
overlap on a day both are in force. That rule is checked here, before HRMS's own
(less strict) check, so the planner can show every conflict at once.

Times travel as "HH:MM" (24 h) between browser and server, but people only ever
see 12-hour times with AM/PM, including in shift names ("BBA 6:00 AM - 7:30 AM").
A shift whose end is not after its start runs past midnight.
"""

import re
from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import add_days, getdate, today

from bb_academy_hrms.utils import permissions as perm

TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)(:\d\d)?$")
DAY = 24 * 60
NAME_PREFIX = "BBA"  # shift names look like "BBA 6:00 AM - 7:30 AM"


# ------------------------------------------------------------------ helpers
def to_minutes(value):
	"""Minutes after midnight for a timedelta (as MariaDB returns Time) or "HH:MM[:SS]"."""
	if isinstance(value, timedelta):
		return int(value.total_seconds() // 60) % DAY
	m = TIME_RE.match(str(value or "").strip())
	if not m:
		frappe.throw(_("Enter a valid time, like 9:30 AM."), frappe.ValidationError)
	return int(m.group(1)) * 60 + int(m.group(2))


def hhmm(minutes):
	return f"{minutes // 60 % 24:02d}:{minutes % 60:02d}"


def time12(minutes):
	"""390 -> "6:30 AM", 1290 -> "9:30 PM"."""
	h, m = divmod(minutes % DAY, 60)
	return f"{h % 12 or 12}:{m:02d} {'PM' if h >= 12 else 'AM'}"


def shift_name_for(*segments):
	"""Shift name from (start, end) minute pairs: "BBA 6:00 AM - 7:30 AM & 4:30 PM - 9:30 PM"."""
	return f"{NAME_PREFIX} " + " & ".join(f"{time12(a)} - {time12(b)}" for a, b in segments)


SEGMENT_RE = re.compile(r"(\d{1,2}):(\d{2})\s*([AP]M)\s*-\s*(\d{1,2}):(\d{2})\s*([AP]M)", re.I)


def _clock(h, m, meridiem):
	return (int(h) % 12 + (12 if meridiem.upper() == "PM" else 0)) * 60 + int(m)


def sessions_of(name, start, end):
	"""[(start, end)] minutes of a shift's working sessions, end > start (overnight parts run past 1440).

	A split shift is one Shift Type whose name lists its sessions
	("BBA 6:15 AM - 7:45 AM & 4:30 PM - 9:30 PM"); the gap between them is not working time.
	Falls back to one session (start, end) when the name does not spell out sessions that fit
	inside the shift's own start and end.
	"""
	if end <= start:
		end += DAY
	segs = []
	for g in SEGMENT_RE.findall(name or ""):
		a, b = _clock(*g[:3]), _clock(*g[3:])
		while a < start:
			a += DAY
		while b <= a:
			b += DAY
		segs.append((a, b))
	ok = (
		segs
		and segs[0][0] == start
		and segs[-1][1] == end
		and all(segs[i][1] <= segs[i + 1][0] for i in range(len(segs) - 1))
	)
	return segs if ok else [(start, end)]


def span(start, end):
	"""(start, end) in minutes with end > start; overnight shifts end after 1440."""
	return (start, end + DAY if end <= start else end)


def times_overlap(a, b):
	"""Do two daily shifts (start, end minutes) overlap? Overnight parts spill into the next day."""
	a, b = span(*a), span(*b)
	return any(a[0] < b[1] + d and b[0] + d < a[1] for d in (-DAY, 0, DAY))


def dates_overlap(a_from, a_to, b_from, b_to):
	a_from, b_from = getdate(a_from), getdate(b_from)
	a_to = getdate(a_to) if a_to else None
	b_to = getdate(b_to) if b_to else None
	return (a_to is None or a_to >= b_from) and (b_to is None or b_to >= a_from)


def _shift_types():
	return {
		t.name: frappe._dict(name=t.name, start=to_minutes(t.start_time), end=to_minutes(t.end_time))
		for t in frappe.get_all("Shift Type", fields=["name", "start_time", "end_time"], ignore_permissions=True)
	}


def _assignments(employees=None, include_past=False):
	filters = {"docstatus": 1, "status": "Active"}
	if employees is not None:
		filters["employee"] = ["in", list(employees) or [""]]
	rows = frappe.get_all(
		"Shift Assignment",
		filters=filters,
		fields=["name", "employee", "shift_type", "start_date", "end_date"],
		order_by="start_date asc",
		ignore_permissions=True,
	)
	if include_past:
		return rows
	t = getdate(today())
	return [r for r in rows if not r.end_date or getdate(r.end_date) >= t]


def _shift_row(a, st):
	return {
		"assignment": a.name,
		"shift_type": a.shift_type,
		"start": hhmm(st.start),
		"end": hhmm(st.end),
		# the working sessions: two for a split shift ("6:15 AM - 7:45 AM & 4:30 PM - 9:30 PM")
		"sessions": [{"start": hhmm(x), "end": hhmm(y)} for x, y in sessions_of(st.name, st.start, st.end)],
		"from_date": str(a.start_date),
		"to_date": str(a.end_date) if a.end_date else None,
	}


WEEK = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def work_days(employees):
	"""{employee: [0..6]} weekdays each employee comes in (Monday = 0), from their holiday list.

	A weekday counts as off when the list has weekly offs on it around today. A list that has
	run out (no weekly offs near today) is read from its last four weeks of weekly offs.
	A list with no weekly offs at all means every day is a working day.
	"""
	from bb_academy_hrms.api.holidays import holiday_list_for, linked_lists

	by_list = {}
	for e in employees:
		by_list.setdefault(e.get("holiday_list") or holiday_list_for(e.name), []).append(e.name)
	t = getdate(today())
	out = {}
	for hl, names in by_list.items():
		off = set()
		if hl:
			dates = [
				getdate(d)
				for d in frappe.get_all(
					"Holiday",
					filters={"parent": ["in", linked_lists(hl)], "weekly_off": 1, "holiday_date": ["<=", add_days(t, 28)]},
					order_by="holiday_date desc",
					limit=60,
					pluck="holiday_date",
					ignore_permissions=True,
				)
			]
			if dates:
				latest = dates[0]
				off = {d.weekday() for d in dates if (latest - d).days < 28}
		days = [d for d in range(7) if d not in off]
		for n in names:
			out[n] = days
	return out


def employee_shifts(employee, types=None):
	"""Current and upcoming shifts of one employee, earliest first (no permission check)."""
	types = types or _shift_types()
	rows = [_shift_row(a, types[a.shift_type]) for a in _assignments([employee]) if a.shift_type in types]
	return sorted(rows, key=lambda s: (s["start"], s["from_date"]))


def find_conflicts(employee, start, end, from_date, to_date, exclude=(), types=None, existing=None):
	"""Existing allocations of `employee` that clash with a new start/end over from..to."""
	types = types or _shift_types()
	rows = existing if existing is not None else _assignments([employee], include_past=True)
	out = []
	for r in rows:
		if r.employee != employee or r.name in exclude:
			continue
		st = types.get(r.shift_type)
		if not st or not dates_overlap(from_date, to_date, r.start_date, r.end_date):
			continue
		if times_overlap((start, end), (st.start, st.end)):
			out.append(
				{
					"assignment": r.name,
					"shift_type": r.shift_type,
					"start": hhmm(st.start),
					"end": hhmm(st.end),
					"from_date": str(r.start_date),
					"to_date": str(r.end_date) if r.end_date else None,
				}
			)
	return out


def _validate_window(start, end, from_date, to_date):
	if start == end:
		frappe.throw(_("Start and end time cannot be the same."), title=_("Check the Timing"))
	if not from_date:
		frappe.throw(_("Choose the date the shift starts from."), title=_("Start Date Needed"))
	if to_date and getdate(to_date) < getdate(from_date):
		frappe.throw(_("The end date is before the start date."), title=_("Check the Dates"))


def ensure_shift_type(start, end, shift_name=None, types=None):
	"""Reuse the shift type with exactly these times, or create one."""
	types = types or _shift_types()
	shift_name = (shift_name or "").strip()
	if shift_name and shift_name in types:
		st = types[shift_name]
		if (st.start, st.end) == (start, end):
			return shift_name
		frappe.throw(
			_("A shift named {0} already exists with different timings ({1} - {2}). Choose another name.").format(
				frappe.bold(shift_name), time12(st.start), time12(st.end)
			),
			title=_("Name Taken"),
		)
	if not shift_name:
		same = [t.name for t in types.values() if (t.start, t.end) == (start, end)]
		if same:
			return sorted(same, key=len)[0]
		base = shift_name = shift_name_for((start, end))
		n = 2
		while shift_name in types:
			shift_name = f"{base} ({n})"
			n += 1
	doc = frappe.new_doc("Shift Type")
	doc.name = shift_name
	doc.start_time = hhmm(start) + ":00"
	doc.end_time = hhmm(end) + ":00"
	doc.flags.ignore_permissions = True
	doc.insert(set_name=shift_name)
	return doc.name


def _allow_multiple_shifts():
	"""HRMS refuses a second shift on the same date unless this HR setting is on."""
	if not frappe.db.get_single_value("HR Settings", "allow_multiple_shift_assignments"):
		frappe.db.set_single_value("HR Settings", "allow_multiple_shift_assignments", 1)
		return True
	return False


def _new_assignment(emp, shift_type, from_date, to_date):
	doc = frappe.new_doc("Shift Assignment")
	doc.employee = emp.name
	doc.employee_name = emp.employee_name
	doc.department = emp.department
	doc.company = emp.company
	doc.shift_type = shift_type
	doc.start_date = getdate(from_date)
	doc.end_date = getdate(to_date) if to_date else None
	doc.status = "Active"
	doc.flags.ignore_permissions = True
	previous = frappe.flags.mute_messages
	frappe.flags.mute_messages = True  # HRMS's "already has a shift on these dates" warning
	try:
		doc.insert()
		doc.submit()
	finally:
		frappe.flags.mute_messages = previous
	return doc.name


def _employee(name):
	emp = frappe.db.get_value(
		"Employee", name, ["name", "employee_name", "department", "company", "status"], as_dict=True
	)
	if not emp:
		frappe.throw(_("Employee {0} not found.").format(name), frappe.DoesNotExistError)
	if emp.status != "Active":
		frappe.throw(_("{0} is not an active employee.").format(emp.employee_name))
	return emp


def _parse_list(value):
	if isinstance(value, str):
		value = frappe.parse_json(value)
	return [v for v in (value or []) if v]


# ---------------------------------------------------------------- endpoints
@frappe.whitelist(methods=["GET"])
def get_planner():
	"""Employees with their current and upcoming shifts, and every shift timing."""
	from bb_academy_hrms.api.team import photo_url  # team imports shifts

	perm.require_hr()
	types = _shift_types()
	employees = frappe.get_all(
		"Employee",
		filters={"status": "Active"},
		fields=["name", "employee_name", "designation", "department", "image", "holiday_list"],
		order_by="employee_name asc",
		ignore_permissions=True,
	)
	days = work_days(employees)
	for e in employees:
		e.work_days = days.get(e.name, list(range(7)))
		e.pop("holiday_list", None)
		e.image = photo_url(e.name, e.image)
	by_emp = {}
	for a in _assignments([e.name for e in employees]):
		st = types.get(a.shift_type)
		if not st:
			continue
		by_emp.setdefault(a.employee, []).append(_shift_row(a, st))
	usage = {}
	for e in employees:
		e.shifts = sorted(by_emp.get(e.name, []), key=lambda s: (s["start"], s["from_date"]))
		for s in e.shifts:
			usage.setdefault(s["shift_type"], set()).add(e.name)

	return {
		"today": today(),
		"employees": employees,
		"shift_types": sorted(
			[
				{
					"name": t.name,
					"start": hhmm(t.start),
					"end": hhmm(t.end),
					"employees": sorted(usage.get(t.name, ())),
				}
				for t in types.values()
			],
			key=lambda t: (t["start"], t["end"], t["name"]),
		),
		"departments": sorted({e.department for e in employees if e.department}),
		"multiple_allowed": bool(frappe.db.get_single_value("HR Settings", "allow_multiple_shift_assignments")),
	}


@frappe.whitelist(methods=["GET"])
def get_shift_types():
	"""Every shift timing with who is on it now: for allocating from an employee's own page."""
	perm.require_hr()
	usage = {}
	for a in _assignments():
		usage.setdefault(a.shift_type, set()).add(a.employee)
	return sorted(
		[
			{"name": t.name, "start": hhmm(t.start), "end": hhmm(t.end), "employees": sorted(usage.get(t.name, ()))}
			for t in _shift_types().values()
		],
		key=lambda t: (t["start"], t["end"], t["name"]),
	)


@frappe.whitelist(methods=["POST"])
def allocate(employees, from_date, to_date=None, shift_type=None, start_time=None, end_time=None, shift_name=None):
	"""Give one shift to several employees. Nothing is saved if any of them would clash."""
	perm.require_hr()
	names = list(dict.fromkeys(_parse_list(employees)))
	if not names:
		frappe.throw(_("Select at least one employee."), title=_("No Employees"))
	types = _shift_types()
	if shift_type:
		if shift_type not in types:
			frappe.throw(_("Shift {0} not found.").format(shift_type), frappe.DoesNotExistError)
		start, end = types[shift_type].start, types[shift_type].end
	else:
		start, end = to_minutes(start_time), to_minutes(end_time)
	to_date = to_date or None
	_validate_window(start, end, from_date, to_date)

	emps = [_employee(n) for n in names]
	existing = _assignments(names, include_past=True)
	conflicts = []
	for emp in emps:
		clash = find_conflicts(emp.name, start, end, from_date, to_date, types=types, existing=existing)
		if clash:
			conflicts.append({"employee": emp.name, "employee_name": emp.employee_name, "conflicts": clash})
	if conflicts:
		return {"ok": False, "conflicts": conflicts}

	shift_type = shift_type or ensure_shift_type(start, end, shift_name, types)
	enabled = False
	if any(dates_overlap(from_date, to_date, r.start_date, r.end_date) for r in existing):
		enabled = _allow_multiple_shifts()
	created = [_new_assignment(emp, shift_type, from_date, to_date) for emp in emps]
	return {"ok": True, "created": len(created), "shift_type": shift_type, "enabled_multiple": enabled}


@frappe.whitelist(methods=["POST"])
def update_assignment(assignment, start_time, end_time, from_date, to_date=None):
	"""Change one employee's shift timing and/or dates.

	Past days keep the timing they were worked under: when the timing of a shift that has
	already started changes, the old allocation ends yesterday and the new one runs from today.
	"""
	perm.require_hr()
	old = frappe.get_doc("Shift Assignment", assignment)
	if old.docstatus != 1 or old.status != "Active":
		frappe.throw(_("This shift allocation is no longer active. Reload the page."))
	types = _shift_types()
	start, end = to_minutes(start_time), to_minutes(end_time)
	to_date = to_date or None
	current = types.get(old.shift_type)
	timing_changed = not current or (current.start, current.end) != (start, end)
	t = getdate(today())
	started = getdate(old.start_date) <= t
	if started and getdate(from_date) != getdate(old.start_date):
		from_date = old.start_date  # the start of a running shift is history
	new_from = t if (started and timing_changed) else getdate(from_date)
	_validate_window(start, end, new_from, to_date)
	if to_date and getdate(to_date) < t and timing_changed:
		frappe.throw(_("The end date is in the past. A new timing can only apply from today on."))

	clash = find_conflicts(old.employee, start, end, new_from, to_date, exclude={old.name}, types=types)
	if clash:
		return {"ok": False, "conflicts": [{"employee": old.employee, "employee_name": old.employee_name, "conflicts": clash}]}

	if not timing_changed and getdate(from_date) == getdate(old.start_date):
		old.end_date = getdate(to_date) if to_date else None
		old.flags.ignore_permissions = True
		old.save()
		return {"ok": True, "assignment": old.name, "message": _("Dates updated.")}

	shift_type = ensure_shift_type(start, end, types=types) if timing_changed else old.shift_type
	if started and getdate(old.start_date) < t:
		old.end_date = add_days(t, -1)
		message = _("New timing applies from today; earlier days keep the old timing.")
	else:
		old.status = "Inactive"
		message = _("Shift updated.")
	old.flags.ignore_permissions = True
	old.save()
	others = [r for r in _assignments([old.employee], include_past=True) if r.name != old.name]
	if any(dates_overlap(new_from, to_date, r.start_date, r.end_date) for r in others):
		_allow_multiple_shifts()
	name = _new_assignment(_employee(old.employee), shift_type, new_from, to_date)
	return {"ok": True, "assignment": name, "shift_type": shift_type, "message": message}


@frappe.whitelist(methods=["POST"])
def end_assignment(assignment):
	"""Take a shift away from an employee from today on (earlier days are kept)."""
	perm.require_hr()
	doc = frappe.get_doc("Shift Assignment", assignment)
	if doc.docstatus != 1 or doc.status != "Active":
		frappe.throw(_("This shift allocation is no longer active. Reload the page."))
	t = getdate(today())
	if getdate(doc.start_date) < t:
		doc.end_date = add_days(t, -1)
	else:
		doc.status = "Inactive"
	doc.flags.ignore_permissions = True
	doc.save()
	return {"ok": True}


@frappe.whitelist(methods=["POST"])
def save_shift_type(start_time, end_time, name=None, shift_name=None):
	"""Create a shift timing, or change the timing of an existing one for everyone on it."""
	perm.require_hr()
	start, end = to_minutes(start_time), to_minutes(end_time)
	if start == end:
		frappe.throw(_("Start and end time cannot be the same."), title=_("Check the Timing"))
	types = _shift_types()

	if not name:
		if shift_name and shift_name.strip() in types:
			frappe.throw(_("A shift named {0} already exists.").format(frappe.bold(shift_name)), title=_("Name Taken"))
		return {"ok": True, "name": ensure_shift_type(start, end, shift_name or None, types)}

	if name not in types:
		frappe.throw(_("Shift {0} not found.").format(name), frappe.DoesNotExistError)
	on_it = [a for a in _assignments() if a.shift_type == name]
	others = _assignments({a.employee for a in on_it}, include_past=True)
	conflicts = []
	for a in on_it:
		clash = find_conflicts(
			a.employee, start, end, a.start_date, a.end_date, exclude={a.name}, types=types, existing=others
		)
		if clash:
			conflicts.append(
				{
					"employee": a.employee,
					"employee_name": frappe.db.get_value("Employee", a.employee, "employee_name"),
					"conflicts": clash,
				}
			)
	if conflicts:
		return {"ok": False, "conflicts": conflicts}

	doc = frappe.get_doc("Shift Type", name)
	doc.start_time = hhmm(start) + ":00"
	doc.end_time = hhmm(end) + ":00"
	doc.flags.ignore_permissions = True
	doc.save()
	return {"ok": True, "name": doc.name}


# ------------------------------------------------- shift picker on a new Employee
MORNING_FROM, AFTERNOON_FROM, EVENING_FROM = 4 * 60, 11 * 60, 15 * 60


def period_of(start):
	"""Morning (4 AM - 11 AM), Afternoon (11 AM - 3 PM) or Evening (3 PM onwards, and the small hours)."""
	if MORNING_FROM <= start < AFTERNOON_FROM:
		return "morning"
	if AFTERNOON_FROM <= start < EVENING_FROM:
		return "afternoon"
	return "evening"


@frappe.whitelist(methods=["GET"])
def get_joining_shift_options():
	"""Every shift timing grouped Morning / Afternoon / Evening, for the dialog shown when an Employee is created.

	Timings with more than one session a day ("6:00 AM - 7:30 AM & 4:30 PM - 9:30 PM") go in "split".
	"""
	perm.require_hr()
	usage = {}
	for a in _assignments():
		usage.setdefault(a.shift_type, set()).add(a.employee)
	groups = {"morning": [], "afternoon": [], "evening": [], "split": []}
	for t in _shift_types().values():
		key = "split" if "&" in t.name else period_of(t.start)
		label = t.name[len(NAME_PREFIX) :].strip(" -") if t.name.startswith(NAME_PREFIX) else t.name
		groups[key].append(
			{
				"name": t.name,
				"label": label if key == "split" else f"{time12(t.start)} - {time12(t.end)}",
				"start": hhmm(t.start),
				"end": hhmm(t.end),
				"employees": len(usage.get(t.name, ())),
			}
		)
	for key, rows in groups.items():
		# several Shift Types can share one timing ("6.15 am to 7.45 am", "BBA 6:15 AM - 7:45 AM"):
		# show it once, as the type most employees are on (the standard "BBA ..." name on a tie)
		best = {}
		for r in rows:
			k = (r["start"], r["end"]) if key != "split" else r["name"]
			rank = (r["employees"], r["name"].startswith(NAME_PREFIX + " "))
			if k not in best or rank > best[k][0]:
				best[k] = (rank, r)
		groups[key] = sorted((r for _rank, r in best.values()), key=lambda r: (r["start"], r["end"], r["name"]))
	return groups


@frappe.whitelist(methods=["POST"])
def assign_joining_shifts(employee, from_date, shift_types=None, start_time=None, end_time=None):
	"""Give a new employee the timings picked in the joining dialog (several are fine if they don't overlap).

	start_time/end_time add one more timing that is not in the list yet. Nothing is saved if any clash.
	"""
	perm.require_hr()
	emp = _employee(employee)
	types = _shift_types()
	picked = []  # (shift_type or None, start, end)
	for name in dict.fromkeys(_parse_list(shift_types)):
		if name not in types:
			frappe.throw(_("Shift {0} not found.").format(name), frappe.DoesNotExistError)
		picked.append((name, types[name].start, types[name].end))
	if start_time or end_time:
		if not (start_time and end_time):
			frappe.throw(_("Enter both the start and the end of the other timing."), title=_("Check the Timing"))
		picked.append((None, to_minutes(start_time), to_minutes(end_time)))
	if not picked:
		frappe.throw(_("Pick at least one shift timing."), title=_("No Shift Selected"))

	for _name, start, end in picked:
		_validate_window(start, end, from_date, None)
	for i, a in enumerate(picked):
		for b in picked[i + 1 :]:
			if times_overlap(a[1:], b[1:]):
				frappe.throw(
					_("{0} and {1} overlap. Pick timings that don't run at the same time.").format(
						frappe.bold(f"{time12(a[1])} - {time12(a[2])}"), frappe.bold(f"{time12(b[1])} - {time12(b[2])}")
					),
					title=_("Shifts Overlap"),
				)

	existing = _assignments([emp.name], include_past=True)
	clashes = []
	for _name, start, end in picked:
		for c in find_conflicts(emp.name, start, end, from_date, None, types=types, existing=existing):
			clashes.append(f"{time12(start)} - {time12(end)} clashes with {c['shift_type']}")
	if clashes:
		frappe.throw("<br>".join(clashes), title=_("Shift Clash"))

	if len(picked) > 1 or any(dates_overlap(from_date, None, r.start_date, r.end_date) for r in existing):
		_allow_multiple_shifts()
	created = []
	for name, start, end in picked:
		name = name or ensure_shift_type(start, end, types=types)
		_new_assignment(emp, name, from_date, None)
		created.append(name)
	return {"ok": True, "shift_types": created}
