"""Job application form sent after registration.

Flow: public Job Enquiry (/job-enquiry) creates a BB HR Job Enquiry → HR
submits a BB HR Job Registration (the ₹300 form-fee bill), which creates the
Job Applicant from the enquiry → the candidate is emailed a private link to /job-application-form?key=…,
which shows the full application form already filled with the enquiry, and
saves back into that Job Applicant.
"""

import frappe
from frappe import _
from frappe.utils import escape_html, format_date, get_time, get_url, now_datetime

FORM_ROUTE = "/job-application-form"
RECEIPT_PRINT_FORMAT = "Job Registration Receipt"

# The application form, by section: (title, [(fieldname, required), ...]).
# Labels, field types and options come from the Job Applicant meta.
APPLICATION_SECTIONS = [
	(
		"Personal Details",
		[
			("applicant_name", 1),
			("phone_number", 1),
			("bbhr_contact_no_2", 0),
			("bbhr_date_of_birth", 1),
			("bbhr_marital_status", 1),
			("bbhr_address", 1),
		],
	),
	(
		"10th STD",
		[
			("bbhr_sslc_school", 0),
			("bbhr_sslc_medium", 0),
			("bbhr_sslc_mark", 0),
			("bbhr_sslc_out_of", 0),
			("bbhr_sslc_percentage", 0),
			("bbhr_sslc_centum", 0),
			("bbhr_sslc_year", 0),
		],
	),
	(
		"12th STD",
		[
			("bbhr_hsc_school", 0),
			("bbhr_hsc_medium", 0),
			("bbhr_hsc_stream", 0),
			("bbhr_hsc_mark", 0),
			("bbhr_hsc_out_of", 0),
			("bbhr_hsc_percentage", 0),
			("bbhr_hsc_centum", 0),
			("bbhr_hsc_year", 0),
		],
	),
	*[
		(
			title,
			[
				(f"bbhr_{p}_college", 0),
				(f"bbhr_{p}_course", 0),
				(f"bbhr_{p}_cgpa", 0),
				(f"bbhr_{p}_percentage", 0),
				(f"bbhr_{p}_timing", 0),
				(f"bbhr_{p}_year", 0),
			],
		)
		for p, title in (("ug", "UG"), ("pg", "PG"), ("bed", "B.Ed"), ("med", "M.Ed / M.Phil / PhD"))
	],
	(
		"Skills & About You",
		[
			("bbhr_languages_known", 1),
			("bbhr_additional_skills", 0),
			("bbhr_hobbies", 0),
			("bbhr_positive_point", 0),
		],
	),
	(
		"Experience Details",
		[
			("bbhr_experience_type", 1),  # Experienced: the page also asks for one block per job
		],
	),
	("Other Details", [("bbhr_medical_problems", 0)]),
]

EDUCATION_SECTIONS = {"10th STD", "12th STD", "UG", "PG", "B.Ed", "M.Ed / M.Phil / PhD"}

# Shorter labels on the form than in the Desk (where the section is implied by the tab).
LABEL_OVERRIDES = {
	"applicant_name": "Full Name",
	"phone_number": "Mobile No",
	"bbhr_contact_no_2": "Alternate Mobile No",
	"bbhr_experience_type": "Are you a Fresher or Experienced?",
}

# Choices for Languages Known; stored as "Tamil, English".
LANGUAGES = (
	"Tamil", "English", "Hindi", "Telugu", "Malayalam", "Kannada", "Urdu",
	"Assamese", "Badaga", "Bengali", "Bhojpuri", "Bodo", "Dogri", "Gujarati", "Kashmiri", "Kodava", "Konkani",
	"Maithili", "Manipuri", "Marathi", "Marwari", "Nepali", "Odia", "Punjabi", "Rajasthani", "Sanskrit", "Santali",
	"Saurashtra", "Sindhi", "Tulu",
	"Arabic", "Chinese", "French", "German", "Indonesian", "Italian", "Japanese", "Korean", "Malay", "Persian",
	"Portuguese", "Russian", "Sinhala", "Spanish", "Thai",
)  # fmt: skip

EDITABLE_FIELDS = {fieldname for _title, fields in APPLICATION_SECTIONS for fieldname, _reqd in fields}
REQUIRED_FIELDS = {fieldname for _title, fields in APPLICATION_SECTIONS for fieldname, reqd in fields if reqd}

# Once HR has moved the candidate past these stages the form is closed.
OPEN_STAGES = ("Applied", "Registered")


def form_url(applicant):
	return get_url(f"{FORM_ROUTE}?key={ensure_key(applicant)}")


def ensure_key(applicant):
	"""The secret in the emailed link; made once per applicant and kept, so old links keep working."""
	if not applicant.get("bbhr_form_key"):
		applicant.db_set("bbhr_form_key", frappe.generate_hash(length=32), update_modified=False)
	return applicant.bbhr_form_key


def applicant_for_key(key):
	"""The Job Applicant for an emailed link, or None."""
	if not key or not isinstance(key, str) or len(key) != 32:
		return None
	name = frappe.db.get_value("Job Applicant", {"bbhr_form_key": key}, "name")
	return frappe.get_doc("Job Applicant", name) if name else None


def is_open(applicant):
	return (applicant.get("bbhr_stage") or "Applied") in OPEN_STAGES and applicant.status != "Rejected"


def form_sections(applicant):
	"""APPLICATION_SECTIONS resolved against the Job Applicant meta, with current values."""
	meta = frappe.get_meta("Job Applicant")
	sections = []
	for title, fields in APPLICATION_SECTIONS:
		rows = []
		for fieldname, reqd in fields:
			df = meta.get_field(fieldname)
			if not df:
				continue
			value = applicant.get(fieldname)
			if df.fieldtype in ("Percent", "Float", "Int") and not value:
				value = None  # stored as 0 when blank; show an empty box
			rows.append(
				{
					"fieldname": fieldname,
					"label": _(LABEL_OVERRIDES.get(fieldname) or _section_label(df.label, title)),
					"fieldtype": df.fieldtype,
					"options": [o for o in (df.options or "").split("\n") if o] if df.fieldtype == "Select" else [],
					"reqd": reqd,
					"read_only": df.read_only,
					"value": "" if value is None else str(value),
				}
			)
		# Education blocks the candidate has nothing in start folded, to keep the page short.
		folded = title in EDUCATION_SECTIONS and not any(r["value"] for r in rows)
		sections.append({"title": _(title), "fields": rows, "folded": folded, "experience": title == "Experience Details"})
	return sections


def experience_rows(applicant):
	"""The applicant's jobs, as the page's experience blocks take them."""
	return [
		{
			**{f: row.get(f) or "" for f in ("work_type", "organization", "job_role", "years", "salary")},
			"currently_working": "Yes" if row.currently_working else "No",
			**{f: get_time(row.get(f)).strftime("%H:%M") if row.get(f) is not None else "" for f in ("start_time", "end_time")},
		}
		for row in applicant.get("bbhr_experiences") or []
	]


def _section_label(label, section):
	"""'10th School Name' under '10th STD' reads better as 'School Name'."""
	for prefix in (section + " ", section.split(" ")[0] + " "):
		if label.startswith(prefix):
			return label[len(prefix) :]
	return label


def send_application_form(applicant, registration=None):
	"""Email the candidate the link to their pre-filled application form (with the fee receipt)."""
	if not applicant.email_id:
		frappe.throw(_("Job Applicant {0} has no email address.").format(applicant.name))

	url = form_url(applicant)
	fee = registration.amount if registration else applicant.get("bbhr_application_fee")
	attachments = []
	if registration:
		try:
			attachments.append(
				frappe.attach_print(
					registration.doctype,
					registration.name,
					file_name=f"Registration Receipt {registration.name}",
					print_format=RECEIPT_PRINT_FORMAT,
				)
			)
		except Exception:
			# The link matters more than the PDF: send without it rather than not at all.
			frappe.log_error(title="BB HR: registration receipt PDF failed")

	frappe.sendmail(
		recipients=[applicant.email_id],
		subject=_("BB Academy: Complete your Job Application"),
		message=_email_body(applicant, url, registration, fee),
		attachments=attachments,
		reference_doctype="Job Applicant",
		reference_name=applicant.name,
	)
	sent_on = now_datetime()
	applicant.db_set("bbhr_form_sent_on", sent_on, update_modified=False)
	if registration:
		registration.db_set("form_sent_on", sent_on, update_modified=False)
	return url


def enquiry_qualifications(applicant):
	"""Levels ticked on the enquiry the applicant came from, e.g. "10th, 12th, UG"."""
	if not applicant.get("bbhr_job_enquiry"):
		return ""
	return frappe.db.get_value("BB HR Job Enquiry", applicant.bbhr_job_enquiry, "qualifications") or ""


def send_enquiry_acknowledgement(enquiry):
	"""Thank the candidate for their enquiry from /job-enquiry; HR reviews it and calls them."""
	if not enquiry.email_id:
		return
	frappe.sendmail(
		recipients=[enquiry.email_id],
		subject=_("BB Academy: We have received your Job Enquiry"),
		message=_acknowledgement_body(enquiry),
		reference_doctype=enquiry.doctype,
		reference_name=enquiry.name,
	)


def _e(v):
	return escape_html(str(v)) if v not in (None, "") else "—"


def _details_table(doc, date_of_birth, address, qualifications):
	details = [
		(_("Name"), doc.applicant_name),
		(_("Mobile No"), doc.phone_number),
		(_("Email"), doc.email_id),
		(_("Date of Birth"), format_date(date_of_birth) if date_of_birth else None),
		(_("Address"), address),
		(_("Qualifications"), qualifications),
	]
	rows = "".join(
		f'<tr><td style="padding:6px 10px;color:#64748b;white-space:nowrap">{_e(k)}</td>'
		f'<td style="padding:6px 10px;color:#0f172a">{_e(v)}</td></tr>'
		for k, v in details
	)
	return f'<table style="border-collapse:collapse;width:100%;font-size:14px;background:#f8fafc;border-radius:8px">{rows}</table>'


def _acknowledgement_body(enquiry):
	return f"""
<div style="font-family:Arial,Helvetica,sans-serif;max-width:560px;margin:auto;color:#0f172a">
  <div style="background:#0b1f3a;padding:18px 20px;border-radius:10px 10px 0 0">
    <div style="color:#fbbf24;font-size:20px;font-weight:700;letter-spacing:.5px">BB ACADEMY</div>
    <div style="color:#fff;font-size:13px">{_("Job Enquiry Received")}</div>
  </div>
  <div style="border:1px solid #e2e8f0;border-top:0;padding:20px;border-radius:0 0 10px 10px">
    <p style="margin:0 0 12px">{_("Dear {0},").format(_e(enquiry.applicant_name))}</p>
    <p style="margin:0 0 12px">{_("Thank you for your interest in working with BB Academy. Your job enquiry form has been submitted successfully.")}</p>
    <p style="margin:0 0 16px">{_("Our team will review your enquiry and get back to you soon on your mobile number or by email.")}</p>
    <p style="margin:0 0 6px;font-weight:700">{_("Details you submitted")}</p>
    {_details_table(enquiry, enquiry.date_of_birth, enquiry.address, enquiry.qualifications)}
    <p style="margin:18px 0 0">{_("Regards,")}<br><b>{_("HR Team, Black Building (BB) Academy Pvt. Ltd.")}</b><br>
    <span style="font-size:12px;color:#64748b">No. 25/10, Vivekananda Street, MGR Nagar, Chennai - 600078 · 7904509575, 9344107040</span></p>
  </div>
</div>"""


def _email_body(applicant, url, registration, fee):
	e = _e
	receipt = ""
	if registration:
		receipt = (
			f'<p style="margin:0 0 16px;padding:12px 14px;background:#ecfdf5;border-radius:8px;color:#065f46">'
			f"{_('Registration {0} received: {1} paid by {2} on {3}.').format(e(registration.name), e(frappe.format_value(fee, {'fieldtype': 'Currency'})), e(registration.payment_mode), e(format_date(registration.registration_date)))}"
			f"</p>"
		)
	return f"""
<div style="font-family:Arial,Helvetica,sans-serif;max-width:560px;margin:auto;color:#0f172a">
  <div style="background:#0b1f3a;padding:18px 20px;border-radius:10px 10px 0 0">
    <div style="color:#fbbf24;font-size:20px;font-weight:700;letter-spacing:.5px">BB ACADEMY</div>
    <div style="color:#fff;font-size:13px">{_("Job Application Form")}</div>
  </div>
  <div style="border:1px solid #e2e8f0;border-top:0;padding:20px;border-radius:0 0 10px 10px">
    <p style="margin:0 0 12px">{_("Dear {0},").format(e(applicant.applicant_name))}</p>
    <p style="margin:0 0 16px">{_("Thank you for registering with BB Academy. Please complete your job application using the button below. We have already filled in the details from your enquiry; please check them and add the rest.")}</p>
    {receipt}
    <p style="text-align:center;margin:22px 0">
      <a href="{url}" style="background:#fbbf24;color:#0b1f3a;text-decoration:none;font-weight:700;padding:12px 26px;border-radius:8px;display:inline-block">{_("Complete Application Form")}</a>
    </p>
    <p style="margin:0 0 6px;font-weight:700">{_("Details from your enquiry")}</p>
    {_details_table(applicant, applicant.bbhr_date_of_birth, applicant.bbhr_address, enquiry_qualifications(applicant))}
    <p style="margin:18px 0 0;font-size:12px;color:#64748b">{_("This link is personal to you; please do not share it. If the button does not work, open:")}<br><a href="{url}">{url}</a></p>
  </div>
</div>"""
