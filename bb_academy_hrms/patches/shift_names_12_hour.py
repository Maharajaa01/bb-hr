"""Rename "BBA 06:00-07:30 & 16:30-21:30" style shift types to "BBA 6:00 AM - 7:30 AM & 4:30 PM - 9:30 PM".

rename_doc carries the new name into every linked record (Shift Assignment, Attendance,
Employee default shift, check-ins ...). Names that are not in the old 24-hour form are left alone.
"""

import re

import frappe

from bb_academy_hrms.api.shifts import shift_name_for

OLD_NAME = re.compile(r"^BBA (\d{2}:\d{2}-\d{2}:\d{2}(?: & \d{2}:\d{2}-\d{2}:\d{2})*)( \(\d+\))?$")


def minutes(hhmm):
	h, m = hhmm.split(":")
	return int(h) * 60 + int(m)


def new_name_for(name):
	m = OLD_NAME.match(name)
	if not m:
		return None
	segments = [tuple(minutes(t) for t in part.split("-")) for part in m.group(1).split(" & ")]
	return shift_name_for(*segments) + (m.group(2) or "")


def execute():
	for name in frappe.get_all("Shift Type", pluck="name"):
		new = new_name_for(name)
		if not new or new == name or frappe.db.exists("Shift Type", new):
			continue
		frappe.rename_doc("Shift Type", name, new, force=True, show_alert=False)
