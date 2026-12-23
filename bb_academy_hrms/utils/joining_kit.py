"""Joining kit on the Employee: items given at joining and what the staff member has paid.

The kit is paid by the staff member after joining; it is never taken from salary.
Item list and fixed prices come from BB HR Settings > Joining Kit Items.
"""

import frappe
from frappe.utils import flt, today


def employee_validate(doc, method=None):
	if doc.get("bbhr_joining_type") and not doc.get("bbhr_kit_items"):
		fill_kit(doc)
	total_due = 0
	for row in doc.get("bbhr_kit_items") or []:
		row.qty = row.qty if row.qty is not None else 1
		row.amount = flt(row.rate) * (row.qty or 0)
		if flt(row.amount_paid) > row.amount:
			frappe.throw(frappe._("Kit row {0} ({1}): paid is more than the amount.").format(row.idx, row.item))
		row.balance = row.amount - flt(row.amount_paid)
		if row.given and not row.given_date:
			row.given_date = today()
		if flt(row.amount_paid) and not row.paid_date:
			row.paid_date = today()
		total_due += row.balance
	doc.bbhr_kit_balance = total_due


def fill_kit(doc):
	settings = frappe.get_cached_doc("BB HR Settings")
	for item in settings.get("kit_items") or []:
		if item.joining_type == doc.bbhr_joining_type:
			doc.append(
				"bbhr_kit_items",
				{"item": item.item, "qty": item.default_qty or 1, "rate": item.amount},
			)


def employee_after_insert(doc, method=None):
	"""An applicant who became an employee has reached the last recruitment stage."""
	if doc.get("job_applicant") and frappe.db.exists("Job Applicant", doc.job_applicant):
		frappe.db.set_value("Job Applicant", doc.job_applicant, "bbhr_stage", "Appointed")
