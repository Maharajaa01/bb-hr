"""Final staff timings and employee IDs from management (Staff Timings & Employee ID.pdf, Dec 2026).

1. Renames each Employee to the ID on the sheet (HR-EMP-00002 -> BB-005); Frappe updates every
   link. Employee Number is set to the same value.
2. Maps each employee to the shift on the sheet from EFFECTIVE_FROM. Allocations that started
   earlier end the day before, so past days keep the timing they were worked under.

Idempotent - safe to re-run:

    bench --site <site> execute bb_academy_hrms.setup.staff_timings_2026_12.execute
"""

from datetime import date, timedelta

import frappe
from frappe.utils import getdate

from bb_academy_hrms.setup import payroll_setup as ps

EFFECTIVE_FROM = date(2026, 12, 15)
ROTATION_UNTIL = date(2027, 12, 31)

# (sheet ID, current record name, sessions, holiday list key or None to leave as is)
# Sessions are (in, out) pairs in 24 h time. ROTATE = S. Logeshwari's half-month rotation.
ROTATE = "rotate"
SHEET = [
	("BB-005", "HR-EMP-00002", [("07:00", "10:15"), ("16:30", "21:45")], None),  # S. Preethi
	("BB-048", "HR-EMP-00042", [("06:00", "07:30"), ("09:30", "11:15"), ("16:45", "22:00")], None),  # M. Priyadharshini
	("BB-107", "HR-EMP-00003", [("06:00", "09:15"), ("16:30", "21:45")], None),  # M. Snega
	("BB-121", "HR-EMP-00007", [("05:45", "07:30"), ("09:45", "11:15"), ("16:30", "21:45")], None),  # R. Roja
	("BB-094", "HR-EMP-00008", [("16:30", "21:45")], None),  # K. Saranya
	("BB-112", "HR-EMP-00006", [("05:45", "07:45"), ("09:30", "12:30"), ("18:15", "21:45")], None),  # M. Madhumidha
	("BB-083", "HR-EMP-00010", ROTATE, None),  # S. Logeshwari
	("BB-123", "HR-EMP-00013", [("16:30", "21:30")], None),  # D. Veeraselvi
	("BB-117", "HR-EMP-00009", [("05:45", "08:30"), ("16:45", "22:30")], None),  # R. Poovizhi Thanaraj
	("BB-141", "HR-EMP-00012", [("16:45", "21:45")], None),  # G.M. Raghavi
	("BB-081", "HR-EMP-00032", [("08:45", "12:15")], None),  # M. Munish Geetha
	("BB-129", "HR-EMP-00011", [("05:45", "07:15"), ("18:15", "21:45")], None),  # M. Anusha
	("BB-172", "HR-EMP-00033", [("06:00", "07:30")], None),  # G. Vinodhini
	("BB-072", "HR-EMP-00017", [("06:00", "09:15"), ("15:00", "21:45")], None),  # A. Sandhiya
	("BB-173", "HR-EMP-00031", [("05:45", "07:15")], None),  # K. Jeevitha
	("BB-174", "HR-EMP-00034", [("06:15", "07:45"), ("16:30", "21:30")], None),  # K. Kreethika
	("BB-182", "HR-EMP-00037", [("06:00", "07:30")], None),  # S. Krithika
	("BB-183", "HR-EMP-00040", [("06:00", "07:30")], None),  # S. Keerthana
	("BB-187", "HR-EMP-00065", [("06:15", "07:45")], None),  # M. Vimala Geetha (status Left: shift skipped)
	("BB-188", "HR-EMP-00066", [("06:15", "07:45")], None),  # Shaik Vasiha
	("BB-190", "HR-EMP-00068", [("06:15", "07:45"), ("16:30", "21:30")], None),  # M. Fathima Juvairiya
	("BB-086", "HR-EMP-00014", [("18:15", "21:45")], None),  # S. Sharulakshmi
	("BB-147", "HR-EMP-00015", [("16:30", "21:30")], None),  # M. Chithra
	("BB-158", "HR-EMP-00022", [("18:15", "21:45")], None),  # S. Sakthi Priya
	("BB-170", "HR-EMP-00029", [("16:30", "21:30")], None),  # K. Buvaneshwari
	("BB-148", "HR-EMP-00016", [("16:30", "21:30")], None),  # R. Krithika
	("BB-168", "HR-EMP-00028", [("18:15", "21:45")], None),  # B. Deepika
	("BB-189", "HR-EMP-00067", [("17:00", "21:30")], None),  # R. Rekha
	("BB-171", "HR-EMP-00030", [("16:15", "21:15")], None),  # R. Tamilarasi
	("BB-181", "HR-EMP-00038", [("17:00", "21:30")], None),  # N. Nivetha
	("BB-186", "HR-EMP-00064", [("16:30", "21:30")], None),  # J. Haritha Rani
	("BB-162", "HR-EMP-00025", [("15:00", "18:30")], ps.SUNDAY_ONLY),  # M. Mageshwari
	("BB-159", "HR-EMP-00023", [("18:00", "21:30")], ps.SATURDAY_ONLY),  # K. Sugaranjani
	("BB-022", "HR-EMP-00027", [("16:30", "20:00")], ps.SUNDAY_ONLY),  # A. Navya
	("BB-185", "HR-EMP-00069", [("18:00", "21:30")], ps.MON_TUE_ONLY),  # B. Benacir
	("BB-152", "HR-EMP-00018", [("18:45", "20:45")], ps.SATURDAY_ONLY),  # J. Yeshwanthi
	("BB-164", "HR-EMP-00026", [("15:45", "19:15")], ps.SUNDAY_ONLY),  # M.R. Geetha
	("BB-163", "HR-EMP-00052", [("16:30", "20:00")], ps.SUNDAY_ONLY),  # C. Suganya
	("BB-191", "HR-EMP-00070", [("06:00", "07:30"), ("17:00", "21:30")], None),  # S. Selva Vinnarasi
]

# S. Logeshwari: evenings on days 1-15 of a month, mornings on days 16 to month end
ROTATE_FIRST_HALF = [("17:45", "22:00")]
ROTATE_SECOND_HALF = [("06:00", "10:15")]


def current_id(sheet_id, old):
	if frappe.db.exists("Employee", sheet_id):
		return sheet_id
	if frappe.db.exists("Employee", old):
		return old
	frappe.throw(f"Neither {sheet_id} nor {old} exists")


def rename(sheet_id, old):
	name = current_id(sheet_id, old)
	if name != sheet_id:
		frappe.rename_doc("Employee", name, sheet_id, force=True, show_alert=False)
	if frappe.db.get_value("Employee", sheet_id, "employee_number") != sheet_id:
		frappe.db.set_value("Employee", sheet_id, "employee_number", sheet_id)


def rotation_plan(start, until):
	"""[(sessions, from, to)] half-month blocks covering start..until."""
	plan, day = [], start
	while day <= until:
		if day.day <= 15:
			end, sessions = day.replace(day=15), ROTATE_FIRST_HALF
		else:
			nxt = (day.replace(day=28) + timedelta(days=4)).replace(day=1)
			end, sessions = nxt - timedelta(days=1), ROTATE_SECOND_HALF
		plan.append((sessions, day, min(end, until)))
		day = end + timedelta(days=1)
	return plan


def active_assignments(employee):
	return frappe.get_all(
		"Shift Assignment",
		filters={"employee": employee, "docstatus": 1, "status": "Active"},
		fields=["name", "shift_type", "start_date", "end_date"],
		order_by="start_date asc",
	)


def apply_plan(employee, plan):
	"""plan = [(shift_type, from, to or None)] from EFFECTIVE_FROM on. Returns True if anything changed."""
	rows = active_assignments(employee)
	future = [
		(r.shift_type, getdate(r.start_date), getdate(r.end_date) if r.end_date else None)
		for r in rows
		if not r.end_date or getdate(r.end_date) >= EFFECTIVE_FROM
	]
	clipped = [(st, max(a, EFFECTIVE_FROM), b) for st, a, b in future]
	if sorted(clipped, key=lambda x: x[1]) == plan:
		return False

	emp = frappe.get_doc("Employee", employee)
	for r in rows:
		if r.end_date and getdate(r.end_date) < EFFECTIVE_FROM:
			continue
		doc = frappe.get_doc("Shift Assignment", r.name)
		if getdate(r.start_date) < EFFECTIVE_FROM:
			doc.end_date = EFFECTIVE_FROM - timedelta(days=1)
		else:
			doc.status = "Inactive"
		doc.save()
	for shift_type, a, b in plan:
		frappe.get_doc(
			{
				"doctype": "Shift Assignment",
				"employee": employee,
				"employee_name": emp.employee_name,
				"department": emp.department,
				"company": emp.company,
				"shift_type": shift_type,
				"start_date": a,
				"end_date": b,
				"status": "Active",
			}
		).submit()
	return True


def execute():
	holiday_lists = ps.setup_holiday_lists()
	report = []
	for sheet_id, old, sessions, holiday_key in SHEET:
		rename(sheet_id, old)
		emp = frappe.get_doc("Employee", sheet_id)
		if emp.status != "Active":
			report.append(f"{sheet_id} {emp.employee_name}: SKIPPED shift, status {emp.status}")
			continue
		if sessions == ROTATE:
			plan = [
				(ps.setup_shift_type(s), a, b) for s, a, b in rotation_plan(EFFECTIVE_FROM, ROTATION_UNTIL)
			]
			default = plan[0][0]
		else:
			default = ps.setup_shift_type(sessions)
			plan = [(default, EFFECTIVE_FROM, None)]
		changed = apply_plan(sheet_id, plan)
		updates = {"default_shift": default}
		if holiday_key:
			updates["holiday_list"] = holiday_lists[holiday_key]
		for field, value in updates.items():
			if emp.get(field) != value:
				frappe.db.set_value("Employee", sheet_id, field, value)
				changed = True
		report.append(f"{sheet_id} {emp.employee_name.strip()}: {'UPDATED' if changed else 'ok'} -> {plan[0][0]}")
	frappe.db.commit()
	print("\n".join(report))
