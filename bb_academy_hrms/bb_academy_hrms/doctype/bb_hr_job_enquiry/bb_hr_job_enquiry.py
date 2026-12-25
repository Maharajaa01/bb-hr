"""Job Enquiry: a candidate's first contact, from /job-enquiry or a walk-in.

Kept apart from Job Applicant: the applicant is created from the enquiry when
its Job Registration (the form-fee bill) is submitted.
"""

import frappe
from frappe.model.document import Document
from frappe.utils import get_time

# Enquiry field → Job Applicant field, copied when the applicant is created.
APPLICANT_FIELDS = {
	"applicant_name": "applicant_name",
	"phone_number": "phone_number",
	"email_id": "email_id",
	"job_opening": "job_title",
	"designation": "designation",
	"staff_type": "bbhr_staff_type",
	"date_of_birth": "bbhr_date_of_birth",
	"marital_status": "bbhr_marital_status",
	"address": "bbhr_address",
	"resume": "resume_attachment",
	"sslc_year": "bbhr_sslc_year",
	"sslc_medium": "bbhr_sslc_medium",
	"hsc_medium": "bbhr_hsc_medium",
	"hsc_stream": "bbhr_hsc_stream",
	"hsc_year": "bbhr_hsc_year",
	"ug_course": "bbhr_ug_course",
	"ug_year": "bbhr_ug_year",
	"pg_course": "bbhr_pg_course",
	"pg_year": "bbhr_pg_year",
}


class BBHRJobEnquiry(Document):
	def validate(self):
		# "Registered" always means there is a paid registration.
		if self.is_registered():
			self.status = "Registered"
		elif self.status == "Registered" or not self.status:
			self.status = "New"

	def is_registered(self):
		return bool(
			not self.is_new()
			and frappe.db.exists("BB HR Job Registration", {"job_enquiry": self.name, "docstatus": 1})
		)

	def get_applicant(self):
		"""Name of the Job Applicant made from this enquiry, or None."""
		return frappe.db.get_value("Job Applicant", {"bbhr_job_enquiry": self.name}, "name")

	def referred_by(self):
		if self.referral_name:
			return f"{self.referral_source}: {self.referral_name}"
		return self.referral_source

	def make_applicant(self):
		"""A new, unsaved Job Applicant pre-filled from this enquiry."""
		applicant = frappe.new_doc("Job Applicant")
		for source, target in APPLICANT_FIELDS.items():
			if self.get(source):
				applicant.set(target, self.get(source))
		# Teaching degrees may be several ("B.Ed, M.Ed"): B.Ed has its own block, M.Ed / M.Phil share one.
		teach = [r for r in self.get("degrees") or [] if r.level == "B.Ed / M.Ed / M.Phil"]
		if not teach and self.teaching_degree:  # enquiries made before the Degrees table
			teach = [frappe._dict(course=x.strip(), status=self.teaching_year) for x in self.teaching_degree.split(",") if x.strip()]
		for prefix, group in (("bbhr_bed", [r for r in teach if r.course == "B.Ed"]), ("bbhr_med", [r for r in teach if r.course != "B.Ed"])):
			if group:
				applicant.set(f"{prefix}_course", ", ".join(r.course for r in group))
				applicant.set(f"{prefix}_year", group[0].status)
		timing = self._format_college_timing()
		if timing:
			rows = self.get("degrees") or []
			for prefix, predicate in (
				("bbhr_ug", lambda r: r.level == "UG"),
				("bbhr_pg", lambda r: r.level == "PG"),
				("bbhr_bed", lambda r: r.level == "B.Ed / M.Ed / M.Phil" and r.course == "B.Ed"),
				("bbhr_med", lambda r: r.level == "B.Ed / M.Ed / M.Phil" and r.course != "B.Ed"),
			):
				if any(predicate(r) and r.status and r.status != "Completed" for r in rows):
					applicant.set(f"{prefix}_timing", timing)
		applicant.bbhr_referred_by = self.referred_by()
		applicant.bbhr_job_enquiry = self.name
		applicant.status = "Open"
		return applicant

	def _format_college_timing(self):
		if not (self.college_start_time and self.college_end_time):
			return None
		fmt = lambda t: get_time(t).strftime("%I:%M %p")
		text = f"{fmt(self.college_start_time)} - {fmt(self.college_end_time)}"
		if self.reach_home_time:
			text += f" (Home: {fmt(self.reach_home_time)})"
		return text
