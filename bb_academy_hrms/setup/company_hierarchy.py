"""One-off seed of the Company Hierarchy chart (BB Academy, paper chart of 2026-12-16).

Run once per site:  bench --site <site> execute bb_academy_hrms.setup.company_hierarchy.seed
After that HR maintains the Hierarchy fields on the Employee form.
Rows whose employee id does not exist on the site are skipped.
"""

import frappe

from bb_academy_hrms.setup.install import HIERARCHY_FIELDS

# order, employee, parent, title, group
CHART = [
	(1, "HR-EMP-00062", None, "MD", None),
	(2, "HR-EMP-00063", "HR-EMP-00062", "Senior Manager", None),
	(3, "BB-005", "HR-EMP-00063", "Manager", None),
	(4, "BB-048", "BB-005", "Assistant Manager", None),
	(5, "BB-121", "BB-048", "TL", None),
	(6, "BB-107", "BB-048", "HR", None),
	(7, "BB-162", "BB-048", "Physics", "Subject Staffs"),
	(8, "BB-164", "BB-048", "Chemistry", "Subject Staffs"),
	(9, "BB-163", "BB-048", "Computer Science", "Subject Staffs"),
	(10, "BB-022", "BB-048", "Biology", "Subject Staffs"),
	(11, "BB-159", "BB-048", "Science", "Subject Staffs"),
	(12, "BB-152", "BB-048", "Social", "Subject Staffs"),
	(13, "BB-185", "BB-048", "Accounts", "Subject Staffs"),
	(14, "BB-172", "BB-048", "Maths", "Subject Staffs"),
	(15, "BB-086", "BB-048", "Maths", "Subject Staffs"),
	(16, "BB-094", "BB-121", "Teaching Incharge 1", None),
	(17, "BB-112", "BB-121", "Teaching Incharge 2", None),
	(18, "BB-081", "BB-121", "Schedule Incharge", None),
	(19, "BB-123", "BB-107", "Social Media Incharge", None),
	(20, "BB-083", "BB-107", "Admin Incharge", None),
	(21, "BB-072", "BB-107", "Data Entry & Typing", None),
	(22, "BB-141", "BB-094", "Asst Incharge", "Part Time Staffs"),
	(23, "BB-147", "BB-094", None, "Part Time Staffs"),
	(24, "BB-158", "BB-094", None, "Part Time Staffs"),
	(25, "BB-170", "BB-094", None, "Part Time Staffs"),
	(26, "BB-148", "BB-094", None, "Part Time Staffs"),
	(27, "BB-168", "BB-094", None, "Part Time Staffs"),
	(28, "BB-171", "BB-094", None, "Part Time Staffs"),
	(29, "BB-174", "BB-094", None, "Part Time Staffs"),
	(30, "BB-173", "BB-094", None, "Part Time Staffs"),
	(31, "BB-182", "BB-094", None, "Part Time Staffs"),
	(32, "BB-183", "BB-094", None, "Part Time Staffs"),
	(33, "BB-181", "BB-112", None, "Internship Staffs"),
	(34, "BB-186", "BB-112", None, "Internship Staffs"),
	(35, "BB-190", "BB-112", None, "Internship Staffs"),
	(36, "BB-191", "BB-112", None, "Internship Staffs"),
	(37, "BB-117", "BB-083", "Asst Incharge", "Admin Staffs"),
	(38, "BB-129", "BB-083", None, "Admin Staffs"),
]


def seed():
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

	create_custom_fields(HIERARCHY_FIELDS, update=True)
	done = []
	for order, emp, parent, title, group in CHART:
		if not frappe.db.exists("Employee", emp):
			continue
		frappe.db.set_value(
			"Employee",
			emp,
			{
				"bbhr_hierarchy_order": order,
				"bbhr_hierarchy_parent": parent if parent and frappe.db.exists("Employee", parent) else None,
				"bbhr_hierarchy_title": title,
				"bbhr_hierarchy_group": group,
			},
			update_modified=False,
		)
		done.append(emp)
	frappe.db.commit()
	return f"placed {len(done)} of {len(CHART)} employees"
