"""BB Academy offer letter: Job Offer defaults and the letterhead logo for print formats."""

import base64
import os

import frappe
from frappe.utils import add_days

LOGO_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "public", "images", "bb_academy_logo.png")


def bb_logo_data_uri():
	"""The logo inline, so it shows in the browser print view and in wkhtmltopdf PDFs alike."""
	key = "bb_academy_logo_data_uri"
	uri = frappe.cache.get_value(key)
	if not uri:
		with open(LOGO_PATH, "rb") as f:
			uri = "data:image/png;base64," + base64.b64encode(f.read()).decode()
		frappe.cache.set_value(key, uri, expires_in_sec=24 * 3600)
	return uri


def job_offer_validate(doc, method=None):
	"""Fill what the offer letter prints, from BB HR Settings and the applicant's Terms Offered."""
	settings = frappe.get_cached_doc("BB HR Settings")
	if not doc.get("bbhr_work_location"):
		doc.bbhr_work_location = settings.get("offer_work_location")
	if not doc.get("bbhr_signatory_name"):
		doc.bbhr_signatory_name = settings.get("offer_signatory_name")
	if not doc.get("bbhr_signatory_designation"):
		doc.bbhr_signatory_designation = settings.get("offer_signatory_designation")
	if not doc.get("bbhr_offer_expiry") and doc.offer_date:
		doc.bbhr_offer_expiry = add_days(doc.offer_date, settings.get("offer_validity_days") or 7)

	if doc.job_applicant and (not doc.get("bbhr_ctc") or not doc.get("bbhr_joining_date") or not doc.get("bbhr_candidate_address")):
		app = frappe.db.get_value(
			"Job Applicant",
			doc.job_applicant,
			[
				"bbhr_address",
				"bbhr_joining_date",
				"bbhr_joining_type",
				"bbhr_internship_stipend",
				"bbhr_full_time_salary",
				"bbhr_part_time_salary",
			],
			as_dict=True,
		)
		if app:
			doc.bbhr_candidate_address = doc.get("bbhr_candidate_address") or app.bbhr_address
			doc.bbhr_joining_date = doc.get("bbhr_joining_date") or app.bbhr_joining_date
			if not doc.get("bbhr_ctc"):
				if app.bbhr_joining_type == "Internship":
					doc.bbhr_ctc = app.bbhr_internship_stipend
				else:
					doc.bbhr_ctc = app.bbhr_full_time_salary or app.bbhr_part_time_salary
