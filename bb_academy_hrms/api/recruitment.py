"""Public (guest) endpoints for the Job Enquiry and Job Application pages.

/job-enquiry           → submit_enquiry: creates a BB HR Job Enquiry.
/job-application-form  → submit_application: updates the Job Applicant, found by the
                         secret key emailed after registration (utils/application_form.py).
"""

import json
import re

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint, getdate, now_datetime, today, validate_email_address

from bb_academy_hrms.utils.application_form import (
	EDITABLE_FIELDS,
	LANGUAGES,
	REQUIRED_FIELDS,
	applicant_for_key,
	is_open,
	send_enquiry_acknowledgement,
)

RESUME_TYPES = {".pdf", ".doc", ".docx"}
PHOTO_TYPES = {".jpg", ".jpeg", ".png"}
MAX_UPLOAD = 5 * 1024 * 1024

MARITAL = {"Single": "Unmarried", "Married": "Married", "Divorced": "Divorced", "Widow": "Widowed"}
CURRENT_STATUS = ("Working", "Studying", "Not Studying & Not Working")
REFERRAL_SOURCES = ("Social Media", "Google Search", "Student", "Friend", "BB Academy Employee", "Neighbour")
REFERRAL_PLATFORMS = ("WhatsApp", "WhatsApp Status", "Instagram", "YouTube", "Facebook")
REFERRAL_WITH_PERSON = ("Student", "Friend", "BB Academy Employee")
EMPLOYEE_REFERRER = ("Present Employee", "Past Employee")

# Qualification levels on the enquiry form, in order.
LEVELS = ("10th", "12th", "UG", "PG", "B.Ed / M.Ed / M.Phil")
UG_COURSES = ("BE / B.Tech", "BCA", "B.Com", "BBA", "B.Sc", "BA")
PG_COURSES = ("MBA", "MCA", "ME / M.Tech", "M.Com", "M.Sc", "MA")
HSC_GROUPS = {
	"Science Group": ("Biology", "Computer Science", "Pure Science"),
	"Commerce Group": ("Business Maths", "Computer Application", "Statistics", "History", "Political Science"),
}
HSC_STREAMS = tuple(s for streams in HSC_GROUPS.values() for s in streams)
MEDIUMS = ("English", "Tamil")
UG_YEARS = ("1st Year", "2nd Year", "3rd Year", "4th Year", "Completed")
TWO_YEARS = ("1st Year", "2nd Year", "Completed")
WORK_TYPES = ("Teaching", "Non-Teaching")
MAX_EXPERIENCES = 10
TEACHING_DEGREES = ("B.Ed", "M.Ed", "M.Phil")


def _clean(value, max_len=140):
	value = re.sub(r"\s+", " ", str(value or "")).strip()
	return value[:max_len]


def _pick(value, allowed, label, required=False):
	value = _clean(value)
	if not value:
		if required:
			frappe.throw(_("Please choose {0}.").format(_(label)))
		return None
	if value not in allowed:
		frappe.throw(_("Invalid {0}.").format(_(label)))
	return value


def _mobile(value, label="Mobile No", required=True):
	digits = re.sub(r"\D", "", str(value or ""))
	if digits.startswith("91") and len(digits) == 12:
		digits = digits[2:]
	if not digits and not required:
		return None
	if not re.fullmatch(r"[6-9]\d{9}", digits):
		frappe.throw(_("Please enter a valid 10-digit {0}.").format(_(label)))
	return "+91" + digits


def _many(values, allowed, label):
	"""A non-empty list of choices from a multi-select (a list, or one string), in form order."""
	if isinstance(values, str):
		values = [values]
	picked = [_clean(v) for v in (values or []) if _clean(v)] if isinstance(values, list) else []
	if not picked:
		frappe.throw(_("Please choose {0}.").format(_(label)))
	if any(v not in allowed for v in picked):
		frappe.throw(_("Invalid {0}.").format(_(label)))
	return [v for v in allowed if v in picked]


def _degrees(q, level, courses, statuses):
	"""Rows for the enquiry's Degrees table from one qualification card."""
	picked = _many(q.get("course"), courses, f"{level} course")
	other = None
	if "Other" in picked:
		other = _clean(q.get("other")) or frappe.throw(_("Please enter your {0} course.").format(level))
	given = {_clean(r.get("course")): r for r in (q.get("degrees") or []) if isinstance(r, dict)}
	this_year = getdate(today()).year
	rows = []
	for course in picked:
		r = given.get(course) or {}
		name = other if course == "Other" else course
		label = name if level == "B.Ed / M.Ed / M.Phil" else f"{level} {name}"
		status = _pick(r.get("status"), statuses, f"{label}: status", required=True)
		year = _year(r.get("year"), f"{label}: year of passing") or _missing(f"{label}: year of passing")
		if status == "Completed" and int(year) > this_year:
			frappe.throw(_("{0}: a completed degree cannot have a year of passing in the future.").format(label))
		cgpa = _number(r.get("cgpa"), f"{label}: CGPA", required=status == "Completed")
		if cgpa is not None and not 0 < cgpa <= 10:
			frappe.throw(_("{0}: CGPA must be above 0 and up to 10.").format(label))
		rows.append({"level": level, "course": name, "status": status, "year_of_passing": year, "cgpa": cgpa})
	return rows


def _number(value, label, required=True):
	value = _clean(value, 10)
	if not value:
		if required:
			frappe.throw(_("Please enter {0}.").format(_(label)))
		return None
	if not re.fullmatch(r"\d+(\.\d*)?|\.\d+", value, re.ASCII):
		frappe.throw(_("{0} must be a number.").format(_(label)))
	return float(value)


def _marks(q, level, year):
	"""(marks obtained, total marks) of a 10th / 12th card; optional only when the year of passing is still to come."""
	required = int(year) <= getdate(today()).year or bool(_clean(q.get("mark")) or _clean(q.get("out_of")))
	mark = _number(q.get("mark"), f"{level} Marks Obtained", required)
	out_of = _number(q.get("out_of"), f"{level} Total Marks", required)
	if mark is None:
		return None, None
	if out_of != int(out_of) or not 0 < out_of <= 10000:
		frappe.throw(_("Please check the {0} Total Marks.").format(level))
	if mark > out_of:
		frappe.throw(_("{0} Marks Obtained cannot be more than the Total Marks.").format(level))
	return mark, int(out_of)


def _split_list(value):
	return [v.strip() for v in str(value or "").split(",") if v.strip()]


def _languages(value, known):
	"""Languages picked from the list (or already on the applicant), as "Tamil, English"."""
	picked = list(dict.fromkeys(_split_list(value)))
	if not picked or any(v not in LANGUAGES and v not in known for v in picked):
		frappe.throw(_("Please choose your languages from the list."))
	return ", ".join(picked)


def _experiences(d):
	"""Rows for the applicant's Work Experience table: one per job."""
	given = d.get("experiences")
	rows = [r for r in given if isinstance(r, dict)] if isinstance(given, list) else []
	if not rows:
		frappe.throw(_("Please add your work experience."))
	if len(rows) > MAX_EXPERIENCES:
		frappe.throw(_("Please add at most {0} jobs.").format(MAX_EXPERIENCES))
	jobs = []
	for i, r in enumerate(rows, 1):
		work_type = _pick(r.get("work_type"), WORK_TYPES, f"Experience {i}: whether you worked as a teacher", required=True)
		place = "School / Institute Name" if work_type == "Teaching" else "Company Name"
		job = {"work_type": work_type}
		for fieldname, label, required in (
			("organization", place, True),
			("job_role", "Job Role", True),
			("years", "Years of Experience", True),
			("salary", "Salary", False),
		):
			job[fieldname] = _clean(r.get(fieldname)) or None
			if required and not job[fieldname]:
				frappe.throw(_("Please fill {0}.").format(f"Experience {i}: {_(label)}"))
		# Working hours only matter for a job they still have.
		current = _pick(r.get("currently_working"), ("Yes", "No"), f"Experience {i}: whether you currently work here", required=True)
		job["currently_working"] = int(current == "Yes")
		if current == "Yes":
			job["start_time"] = _time(r.get("start_time"), f"Experience {i}: Start Time")
			job["end_time"] = _time(r.get("end_time"), f"Experience {i}: End Time")
			if job["start_time"] == job["end_time"]:
				frappe.throw(_("Experience {0}: Start Time and End Time cannot be the same.").format(i))
		jobs.append(job)
	return jobs


def _missing(label):
	frappe.throw(_("Please choose {0}.").format(_(label)))


def _year(value, label):
	value = _clean(value, 4)
	if not value:
		return None
	if not re.fullmatch(r"(19|20)\d{2}", value) or int(value) > getdate(today()).year + 6:
		frappe.throw(_("Invalid {0}.").format(_(label)))
	return value


def _time(value, label, required=True):
	value = _clean(value, 8)
	if not value:
		if required:
			frappe.throw(_("Please enter {0}.").format(_(label)))
		return None
	if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d(:[0-5]\d)?", value):
		frappe.throw(_("Please enter a valid {0}.").format(_(label)))
	return value if len(value) == 8 else f"{value}:00"


def _dob(value):
	try:
		dob = getdate(value)
	except Exception:
		dob = None
	if not dob:
		frappe.throw(_("Please enter your Date of Birth."))
	age = (getdate(today()) - dob).days / 365.25
	if age < 15 or age > 80:
		frappe.throw(_("Please check your Date of Birth."))
	return dob


def _upload(fieldname, allowed, label):
	"""A file posted with the form (multipart), validated; or None."""
	files = getattr(frappe.request, "files", None) if frappe.request else None
	upload = files.get(fieldname) if files else None
	if not upload or not upload.filename:
		return None
	name = re.sub(r"[^\w.\- ]", "_", upload.filename)[-120:]
	ext = ("." + name.rsplit(".", 1)[-1].lower()) if "." in name else ""
	if ext not in allowed:
		frappe.throw(_("{0} must be one of: {1}").format(_(label), ", ".join(sorted(allowed))))
	content = upload.stream.read(MAX_UPLOAD + 1)
	if len(content) > MAX_UPLOAD:
		frappe.throw(_("{0} must be 5 MB or smaller.").format(_(label)))
	if not content:
		return None
	return name, content


def _attach(doc, upload, fieldname):
	name, content = upload
	try:
		_save_file(doc, name, content, fieldname)
	except frappe.ValidationError:
		raise
	except Exception:
		frappe.log_error(title="BB HR: recruitment upload failed")
		frappe.throw(_("We could not read the file {0}. Please upload a valid file.").format(frappe.bold(name)))


def _save_file(doc, name, content, fieldname):
	file = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": name,
			"content": content,
			"attached_to_doctype": doc.doctype,
			"attached_to_name": doc.name,
			"attached_to_field": fieldname,
			"is_private": 1,
		}
	).insert(ignore_permissions=True)
	doc.db_set(fieldname, file.file_url, update_modified=False)


def _payload(data):
	if isinstance(data, str):
		try:
			data = json.loads(data)
		except ValueError:
			frappe.throw(_("Invalid form data."))
	if not isinstance(data, dict):
		frappe.throw(_("Invalid form data."))
	return frappe._dict(data)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=10, seconds=60 * 60)
def submit_enquiry(data):
	"""Public Job Enquiry form → new BB HR Job Enquiry."""
	d = _payload(data)
	resume = _upload("resume", RESUME_TYPES, "Resume")

	name = _clean(d.applicant_name)
	if len(name) < 2:
		frappe.throw(_("Please enter your full name."))
	email = _clean(d.email_id).lower()
	if not email or not validate_email_address(email):
		frappe.throw(_("Please enter a valid email address."))
	if frappe.db.exists("BB HR Job Enquiry", {"email_id": email}) or frappe.db.exists("Job Applicant", {"email_id": email}):
		frappe.throw(
			_("We already have an enquiry with this email. Our team will contact you soon."),
			title=_("Already Received"),
		)
	address = _clean(d.address, 500)
	if len(address) < 5:
		frappe.throw(_("Please enter your address and city."))

	values = {
		"doctype": "BB HR Job Enquiry",
		"applicant_name": name,
		"email_id": email,
		"phone_number": _mobile(d.phone_number),
		"status": "New",
		"enquiry_date": today(),
		"date_of_birth": _dob(d.date_of_birth),
		"address": address,
		"marital_status": MARITAL.get(_pick(d.marital_status, MARITAL, "Marital Status", required=True)),
		"current_status": _pick(d.current_status, CURRENT_STATUS, "Current Status", required=True),
	}

	# Referred / identified by
	source = _pick(d.referral_source, REFERRAL_SOURCES, "how you heard about us", required=True)
	values["referral_source"] = source
	if source == "Social Media":
		values["referral_platform"] = _pick(d.referral_platform, REFERRAL_PLATFORMS, "the platform", required=True)
	elif source in REFERRAL_WITH_PERSON:
		values["referral_name"] = _clean(d.referral_name) or frappe.throw(
			_("Please enter the name of the person who referred you.")
		)
		if source == "BB Academy Employee":
			values["referral_detail"] = _pick(
				d.referral_detail, EMPLOYEE_REFERRER, "whether the employee is present or past", required=True
			)
		else:
			values["referral_detail"] = _clean(d.referral_detail)

	# Qualifications
	quals = d.qualifications if isinstance(d.qualifications, dict) else {}
	levels = [lvl for lvl in LEVELS if isinstance(quals.get(lvl), dict)]
	if not levels:
		frappe.throw(_("Please select at least one educational qualification."))
	values["qualifications"] = ", ".join(levels)

	if "10th" in levels:
		q = quals["10th"]
		values["sslc_medium"] = _pick(q.get("medium"), MEDIUMS, "10th Medium", required=True)
		values["sslc_year"] = _year(q.get("year"), "10th Year of Passing") or _missing("10th Year of Passing")
		values["sslc_mark"], values["sslc_out_of"] = _marks(q, "10th", values["sslc_year"])
	if "12th" in levels:
		q = quals["12th"]
		hsc_group = _pick(q.get("hsc_group"), HSC_GROUPS, "12th Group", required=True)
		values["hsc_group"] = hsc_group
		values["hsc_stream"] = _pick(q.get("stream"), HSC_GROUPS[hsc_group], "12th Stream / Subject", required=True)
		values["hsc_medium"] = _pick(q.get("medium"), MEDIUMS, "12th Medium", required=True)
		values["hsc_year"] = _year(q.get("year"), "12th Year of Passing") or _missing("12th Year of Passing")
		values["hsc_mark"], values["hsc_out_of"] = _marks(q, "12th", values["hsc_year"])
	# UG / PG / teaching degrees: several courses each, every one with its own status and year of passing.
	values["degrees"] = []
	for level, courses, statuses, summary in (
		("UG", UG_COURSES + ("Other",), UG_YEARS, ("ug_course", "ug_year")),
		("PG", PG_COURSES + ("Other",), TWO_YEARS, ("pg_course", "pg_year")),
		("B.Ed / M.Ed / M.Phil", TEACHING_DEGREES, TWO_YEARS, ("teaching_degree", "teaching_year")),
	):
		if level not in levels:
			continue
		values["degrees"].extend(_degrees(quals[level], level, courses, statuses))
		mine = [r for r in values["degrees"] if r["level"] == level]
		values[summary[0]] = ", ".join(r["course"] for r in mine)[:140]
		values[summary[1]] = mine[0]["status"]

	if any(r["status"] != "Completed" for r in values["degrees"]):
		start = _time(d.college_start_time, "College Start Time", required=True)
		end = _time(d.college_end_time, "College End Time", required=True)
		home = _time(d.reach_home_time, "Time to reach home", required=True)
		if end <= start:
			frappe.throw(_("College End Time must be after College Start Time."))
		if home < end:
			frappe.throw(_("Time to reach home cannot be before College End Time."))
		values["college_start_time"] = start
		values["college_end_time"] = end
		values["reach_home_time"] = home

	enquiry = frappe.get_doc(values)
	enquiry.insert(ignore_permissions=True)
	if resume:
		_attach(enquiry, resume, "resume")

	try:
		send_enquiry_acknowledgement(enquiry)
	except Exception:
		# The enquiry is saved either way; a mail problem must not make the candidate resubmit.
		frappe.log_error(title="BB HR: enquiry acknowledgement email failed")

	return {"name": enquiry.name, "applicant_name": enquiry.applicant_name}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60 * 60)
def submit_application(key, data):
	"""Emailed application form → update the registered Job Applicant."""
	applicant = applicant_for_key(key)
	if not applicant:
		frappe.throw(_("This link is not valid. Please use the link in your email."), frappe.PermissionError)
	if not is_open(applicant):
		frappe.throw(_("Your application is already with our team and can no longer be changed."))

	d = _payload(data)
	photo = _upload("bbhr_photo", PHOTO_TYPES, "Photo")
	resume = _upload("resume_attachment", RESUME_TYPES, "Resume")
	meta = frappe.get_meta("Job Applicant")

	known = _split_list(applicant.bbhr_languages_known)
	for fieldname in EDITABLE_FIELDS:
		if fieldname not in d:
			continue
		df = meta.get_field(fieldname)
		value = d.get(fieldname)
		if df.fieldtype == "Small Text":
			value = (str(value or "").strip())[:1000] or None
		else:
			value = _clean(value) or None
		if value and df.fieldtype == "Select" and value not in (df.options or "").split("\n"):
			frappe.throw(_("Invalid {0}.").format(_(df.label)))
		if value and df.fieldtype == "Int":
			try:
				value = int(value)
			except ValueError:
				frappe.throw(_("{0} must be a whole number.").format(_(df.label)))
		if value and df.fieldtype == "Float":
			value = _number(value, df.label)
		if value and df.fieldtype == "Percent":
			try:
				value = float(value)
			except ValueError:
				frappe.throw(_("{0} must be a number.").format(_(df.label)))
			if not 0 <= value <= 100:
				frappe.throw(_("{0} must be between 0 and 100.").format(_(df.label)))
		applicant.set(fieldname, value)

	for fieldname in REQUIRED_FIELDS:
		if not applicant.get(fieldname):
			frappe.throw(_("Please fill {0}.").format(_(meta.get_field(fieldname).label)))
	applicant.bbhr_languages_known = _languages(applicant.bbhr_languages_known, known)
	applicant.set("bbhr_experiences", _experiences(d) if applicant.bbhr_experience_type == "Experienced" else [])
	applicant.phone_number = _mobile(applicant.phone_number)
	applicant.bbhr_contact_no_2 = _mobile(applicant.bbhr_contact_no_2, "Alternate Mobile No", required=False)
	applicant.bbhr_date_of_birth = _dob(applicant.bbhr_date_of_birth)
	if not cint(d.get("declaration")):
		frappe.throw(_("Please tick the declaration that your answers are true and complete."))
	applicant.bbhr_declaration = 1
	applicant.bbhr_form_submitted_on = now_datetime()
	applicant.save(ignore_permissions=True)

	if photo:
		_attach(applicant, photo, "bbhr_photo")
	if resume:
		_attach(applicant, resume, "resume_attachment")
	applicant.add_comment("Info", _("Application form submitted by the candidate."))
	return {"ok": True}
