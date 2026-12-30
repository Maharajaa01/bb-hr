"""Job application form (/job-application-form?key=…), emailed after registration.

Shows the full application form already filled with the enquiry, for the
Job Applicant whose secret key is in the link (utils/application_form.py).
Submits to bb_academy_hrms.api.recruitment.submit_application.
"""

import frappe
from frappe.utils import fmt_money, format_datetime, getdate, today

from bb_academy_hrms.utils.application_form import (
	LANGUAGES,
	applicant_for_key,
	enquiry_qualifications,
	experience_rows,
	form_sections,
	is_open,
)

no_cache = 1
sitemap = 0


def page_context(context):
	"""Shared by both public recruitment pages."""
	# Logged-in staff opening the page still need a CSRF token to post.
	context.csrf_token = frappe.sessions.get_csrf_token()
	frappe.db.commit()  # get_csrf_token may have written the session
	context.no_cache = 1
	context.year = getdate(today()).year
	context.asset_version = "20261230c"


def get_context(context):
	page_context(context)
	applicant = applicant_for_key(frappe.form_dict.get("key"))
	context.state = "invalid"
	if not applicant:
		return context

	context.state = "open" if is_open(applicant) else "closed"
	context.applicant_name = applicant.applicant_name
	context.email_id = applicant.email_id
	context.registration = applicant.get("bbhr_registration")
	context.fee_paid = applicant.get("bbhr_fee_paid")
	context.fee = fmt_money(applicant.get("bbhr_application_fee") or 0, precision=0, currency="INR")
	context.submitted_on = (
		format_datetime(applicant.bbhr_form_submitted_on, "dd-MM-yyyy hh:mm a") if applicant.get("bbhr_form_submitted_on") else None
	)
	context.has_resume = bool(applicant.get("resume_attachment"))
	context.has_photo = bool(applicant.get("bbhr_photo"))
	context.qualifications = enquiry_qualifications(applicant)
	context.sections = form_sections(applicant) if context.state == "open" else []
	context.languages = LANGUAGES
	context.experiences = experience_rows(applicant)
	context.key = frappe.form_dict.get("key")
	return context
