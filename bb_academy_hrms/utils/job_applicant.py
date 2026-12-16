"""Job Applicant hooks for BB Academy's job application form (see setup/recruitment.py)."""

import frappe
from frappe import _
from frappe.utils import getdate, today

# Office Use "Selection" → HRMS status, which drives the Job Offer / Onboarding buttons.
SELECTION_STATUS = {"Selected": "Accepted", "Waiting List": "Hold", "Not Selected": "Rejected"}


def validate(doc, method=None):
	set_age(doc)
	apply_selection(doc)
	if frappe.flags.in_web_form and doc.is_new() and not doc.get("bbhr_declaration"):
		frappe.throw(_("Please tick the declaration that your answers are true and complete."))


def set_age(doc):
	if not doc.get("bbhr_date_of_birth"):
		doc.bbhr_age = None
		return
	born, now = getdate(doc.bbhr_date_of_birth), getdate(today())
	if born > now:
		frappe.throw(_("Date of Birth cannot be in the future."))
	doc.bbhr_age = now.year - born.year - ((now.month, now.day) < (born.month, born.day))


def apply_selection(doc):
	"""Only when Selection itself changes, so a later manual Status edit is kept."""
	if doc.get("bbhr_selection") and doc.has_value_changed("bbhr_selection"):
		doc.status = SELECTION_STATUS[doc.bbhr_selection]
