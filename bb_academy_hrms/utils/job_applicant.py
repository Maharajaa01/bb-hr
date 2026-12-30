"""Job Applicant hooks for BB Academy's job application form (see setup/recruitment.py)."""

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate, today

# Office Use "Selection" → HRMS status, which drives the Job Offer / Onboarding buttons.
SELECTION_STATUS = {"Selected": "Accepted", "Waiting List": "Hold", "Not Selected": "Rejected"}


# Stage reached when an interview result is entered.
COMM_RESULT_STAGE = {"Not Suitable": "Rejected", "Overqualified": "MD Review"}
MD_DECISION_STAGE = {"Rejected": "Rejected"}
DEMO_RESULT_STAGE = {"Passed": "Offer", "Not Passed": "Rejected"}
DEMO_PANEL_ROLES = ("Manager", "Senior", "HR")


def validate(doc, method=None):
	set_age(doc)
	set_school_percentages(doc)
	check_cgpas(doc)
	apply_selection(doc)
	set_form_fee(doc)
	update_stage(doc)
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


SCHOOL_LEVELS = (("bbhr_sslc", "10th"), ("bbhr_hsc", "12th"))


def set_school_percentages(doc):
	"""10th / 12th Percentage = Mark / Out Of Marks × 100.

	Mark is free text (older records may hold e.g. "450/500"); when it or Out Of
	is not filled in as a number the stored percentage is left as it is.
	"""
	for prefix, title in SCHOOL_LEVELS:
		mark, out_of = (doc.get(f"{prefix}_mark") or "").strip(), cint(doc.get(f"{prefix}_out_of"))
		if out_of < 0:
			frappe.throw(_("{0} Out Of Marks cannot be negative.").format(title))
		if not mark or not out_of:
			continue
		try:
			mark = float(mark)
		except ValueError:
			continue
		if mark < 0 or mark > out_of:
			frappe.throw(_("{0} Mark must be between 0 and the Out Of Marks ({1}).").format(title, out_of))
		doc.set(f"{prefix}_percentage", flt(mark * 100 / out_of, 2))


def check_cgpas(doc):
	for prefix in ("bbhr_ug", "bbhr_pg", "bbhr_bed", "bbhr_med"):
		if not 0 <= flt(doc.get(f"{prefix}_cgpa")) <= 10:
			frappe.throw(_("{0} must be from 0 to 10.").format(_(doc.meta.get_label(f"{prefix}_cgpa"))))


def apply_selection(doc):
	"""Only when Selection itself changes, so a later manual Status edit is kept."""
	if doc.get("bbhr_selection") and doc.has_value_changed("bbhr_selection"):
		doc.status = SELECTION_STATUS[doc.bbhr_selection]


def set_form_fee(doc):
	"""New applicants get the form fee from BB HR Settings; the amount is kept as charged."""
	if doc.is_new() and not doc.get("bbhr_application_fee"):
		doc.bbhr_application_fee = frappe.db.get_single_value("BB HR Settings", "application_fee") or 0
	if not doc.get("bbhr_stage"):
		doc.bbhr_stage = "Applied"


def _after_approval(doc):
	"""Teaching staff go on to the demo class; everyone else straight to the offer."""
	return "Demo Class" if doc.get("bbhr_staff_type") == "Teaching" else "Offer"


def update_stage(doc):
	"""Move the stage on from the result just entered (only when that result changes)."""
	if doc.get("bbhr_demo_result") and doc.get("bbhr_staff_type") != "Teaching":
		frappe.throw(_("A demo class result is only for Teaching staff. Set Staff Type to Teaching first."))

	stage = None
	if doc.get("bbhr_comm_result") and doc.has_value_changed("bbhr_comm_result"):
		stage = COMM_RESULT_STAGE.get(doc.bbhr_comm_result) or _after_approval(doc)
	if doc.get("bbhr_md_decision") and doc.has_value_changed("bbhr_md_decision"):
		stage = MD_DECISION_STAGE.get(doc.bbhr_md_decision) or _after_approval(doc)
	if doc.get("bbhr_demo_result") and doc.has_value_changed("bbhr_demo_result"):
		stage = DEMO_RESULT_STAGE[doc.bbhr_demo_result]
	if stage:
		doc.bbhr_stage = stage

	if doc.bbhr_stage in ("Applied", "Registered") and doc.get("bbhr_comm_date") and not doc.get("bbhr_comm_result"):
		doc.bbhr_stage = "Communication Test"
	if doc.bbhr_stage == "Demo Class" and not doc.get("bbhr_demo_panel"):
		for role in DEMO_PANEL_ROLES:
			doc.append("bbhr_demo_panel", {"panel_role": role})
	if doc.bbhr_stage == "Rejected" and doc.has_value_changed("bbhr_stage"):
		doc.status = "Rejected"
