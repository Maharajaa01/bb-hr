"""Job Registration: the form-fee bill for a job enquiry.

Submitting it creates the Job Applicant from the Job Enquiry (stage
"Registered", fee paid) and emails the candidate the pre-filled application
form (see utils/application_form.py). Cancelling it undoes the fee and stage;
the applicant is kept and used again if the enquiry is re-registered.

A candidate who applied directly on /apply has no enquiry: their Job
Applicant is registered instead.
"""

import frappe
from frappe import _
from frappe.model.document import Document

from bb_academy_hrms.utils.application_form import send_application_form


class BBHRJobRegistration(Document):
	def validate(self):
		if not self.amount:
			self.amount = frappe.db.get_single_value("BB HR Settings", "application_fee") or 0
		if self.payment_mode == "Cash":
			self.reference_no = None

		self.set_candidate()
		if not self.email_id:
			frappe.throw(_("Add the candidate's email address first: the application form is sent there."))
		self.check_not_registered()

	def set_candidate(self):
		"""Link the enquiry and its applicant to each other, and copy the contact details."""
		if not self.job_enquiry and self.job_applicant:
			self.job_enquiry = frappe.db.get_value("Job Applicant", self.job_applicant, "bbhr_job_enquiry")

		source = None
		if self.job_enquiry:
			source = frappe.get_doc("BB HR Job Enquiry", self.job_enquiry)
			if source.status == "Closed":
				frappe.throw(_("Job Enquiry {0} is closed.").format(self.job_enquiry))
			self.job_applicant = source.get_applicant()
		if self.job_applicant:
			source = frappe.get_doc("Job Applicant", self.job_applicant)
			if source.status == "Rejected" or source.bbhr_stage == "Rejected":
				frappe.throw(_("Job Applicant {0} is rejected.").format(self.job_applicant))
		if not source:
			frappe.throw(_("Please choose the Job Enquiry to register."))

		for fieldname in ("applicant_name", "phone_number", "email_id"):
			self.set(fieldname, source.get(fieldname))

	def check_not_registered(self):
		for fieldname in ("job_enquiry", "job_applicant"):
			if not self.get(fieldname):
				continue
			other = frappe.db.get_value(
				"BB HR Job Registration",
				{fieldname: self.get(fieldname), "docstatus": 1, "name": ("!=", self.name)},
			)
			if other:
				frappe.throw(_("{0} is already registered by {1}.").format(self.applicant_name, other))

	def on_submit(self):
		if self.job_applicant:
			applicant = frappe.get_doc("Job Applicant", self.job_applicant)
		else:
			applicant = frappe.get_doc("BB HR Job Enquiry", self.job_enquiry).make_applicant()
		applicant.bbhr_fee_paid = 1
		applicant.bbhr_application_fee = self.amount
		applicant.bbhr_fee_payment_mode = self.payment_mode
		applicant.bbhr_registration = self.name
		if (applicant.bbhr_stage or "Applied") == "Applied":
			applicant.bbhr_stage = "Registered"
		applicant.save(ignore_permissions=True)
		if not self.job_applicant:
			self.db_set("job_applicant", applicant.name)
		self.update_enquiry()

		send_application_form(applicant, self)
		frappe.msgprint(
			_("Registered. The application form was emailed to {0}.").format(applicant.email_id),
			indicator="green",
			alert=True,
		)

	def on_cancel(self):
		self.update_enquiry()
		applicant = frappe.get_doc("Job Applicant", self.job_applicant)
		if applicant.bbhr_registration != self.name:
			return
		applicant.bbhr_fee_paid = 0
		applicant.bbhr_registration = None
		if applicant.bbhr_stage == "Registered":
			applicant.bbhr_stage = "Applied"
		applicant.save(ignore_permissions=True)

	def update_enquiry(self):
		"""The enquiry works out its own status from its registrations."""
		if self.job_enquiry:
			frappe.get_doc("BB HR Job Enquiry", self.job_enquiry).save(ignore_permissions=True)

	@frappe.whitelist()
	def resend_application_form(self):
		if self.docstatus != 1:
			frappe.throw(_("Submit the registration first."))
		applicant = frappe.get_doc("Job Applicant", self.job_applicant)
		applicant.check_permission("write")
		send_application_form(applicant, self)
		return applicant.email_id
