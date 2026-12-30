"""BB Academy's recruitment: enquiry, application form, interview and joining kit.

Enquiry (brochure) → Registration (form fee) → Communication Test (HR) → MD Review (only if
overqualified) → Demo Class (teaching staff) → Job Offer → Appointment Letter
→ Employee, who gets a joining kit to pay for after joining.

Enquiries are "BB HR Job Enquiry" records; submitting the "BB HR Job Registration"
creates the Job Applicant. Job Applicant is kept (not a new doctype) because Interview, Job Offer,
Appointment Letter and Employee Onboarding all link to it. Name, Contact No.1
and Email Id are the standard applicant_name, phone_number and email_id fields.
The public form is the "bb-job-application" web form (/apply).
"""

import os

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.custom.doctype.property_setter.property_setter import make_property_setter

MEDIUM = "\nEnglish\nTamil"
HSC_STREAMS = "\nBiology\nComputer Science\nPure Science\nBusiness Maths\nComputer Application\nStatistics\nHistory\nPolitical Science"
UG_YEARS = "\n1st Year\n2nd Year\n3rd Year\n4th Year\nCompleted"
TWO_YEARS = "\n1st Year\n2nd Year\nCompleted"
RATING = "\nPerfect\nOk\nNot Ok"
JOINING_TYPES = "\nInternship\nPermanent"
STAGES = "Applied\nRegistered\nCommunication Test\nMD Review\nDemo Class\nOffer\nAppointed\nRejected"


def _school(prefix, title, after, stream=False):
	"""10th / 12th STD block: school, medium, mark, out of, percentage (calculated), centum, year (and 12th stream)."""
	fields = [
		{"fieldname": f"{prefix}_school", "fieldtype": "Data", "label": f"{title} School Name", "insert_after": after},
		{
			"fieldname": f"{prefix}_medium",
			"fieldtype": "Select",
			"label": f"{title} Medium of Education",
			"options": MEDIUM,
			"insert_after": f"{prefix}_school",
		},
		{"fieldname": f"{prefix}_mark", "fieldtype": "Data", "label": f"{title} Mark", "insert_after": f"{prefix}_medium"},
		{
			"fieldname": f"{prefix}_out_of",
			"fieldtype": "Int",
			"label": f"{title} Out Of Marks",
			"description": "Total marks, e.g. 500.",
			"insert_after": f"{prefix}_mark",
		},
		{
			"fieldname": f"{prefix}_percentage",
			"fieldtype": "Percent",
			"label": f"{title} Percentage (%)",
			"description": "Calculated from Mark and Out Of Marks.",
			"read_only": 1,
			"insert_after": f"{prefix}_out_of",
		},
		{
			"fieldname": f"{prefix}_centum",
			"fieldtype": "Data",
			"label": f"{title} Centum In",
			"description": "Subjects with 100 marks, if any.",
			"insert_after": f"{prefix}_percentage",
		},
		{"fieldname": f"{prefix}_year", "fieldtype": "Data", "label": f"{title} Year of Passing", "insert_after": f"{prefix}_centum"},
	]
	if stream:
		fields.append(
			{
				"fieldname": f"{prefix}_stream",
				"fieldtype": "Select",
				"label": f"{title} Stream",
				"options": HSC_STREAMS,
				"insert_after": f"{prefix}_year",
			}
		)
	return fields


def _hidden(after, *fields):
	rows = []
	for fieldname, label in fields:
		rows.append({"fieldname": fieldname, "fieldtype": "Data", "label": label, "hidden": 1, "insert_after": after})
		after = fieldname
	return rows


def _folds(prefix):
	"""A section that starts closed until the candidate has something in it."""
	return {
		"collapsible": 1,
		"collapsible_depends_on": f"eval:doc.{prefix}_course || doc.{prefix}_college || doc.{prefix}_year",
	}


def _college(prefix, title, after, years):
	"""UG / PG / B.Ed / M.Ed block: college, course, CGPA, percentage, timing, current year."""
	return [
		{"fieldname": f"{prefix}_college", "fieldtype": "Data", "label": f"{title} College Name", "insert_after": after},
		{
			"fieldname": f"{prefix}_course",
			"fieldtype": "Data",
			"label": f"{title} Course & Department",
			"insert_after": f"{prefix}_college",
		},
		{
			"fieldname": f"{prefix}_cgpa",
			"fieldtype": "Float",
			"label": f"{title} CGPA (out of 10)",
			"precision": "2",
			"insert_after": f"{prefix}_course",
		},
		{
			"fieldname": f"{prefix}_percentage",
			"fieldtype": "Percent",
			"label": f"{title} Percentage (%)",
			"insert_after": f"{prefix}_cgpa",
		},
		{
			"fieldname": f"{prefix}_timing",
			"fieldtype": "Data",
			"label": f"{title} College Timing",
			"depends_on": f"eval:doc.{prefix}_year != 'Completed' && (doc.{prefix}_year || doc.{prefix}_timing)",
			"insert_after": f"{prefix}_percentage",
		},
		{
			"fieldname": f"{prefix}_year",
			"fieldtype": "Select",
			"label": f"{title} Current Year / Status",
			"options": years,
			"insert_after": f"{prefix}_timing",
		},
	]


# ── Stage, and the registration (form fee) the applicant came from ──
# The enquiry itself is a separate record: DocType "BB HR Job Enquiry".
REGISTRATION_FIELDS = [
	{
		"fieldname": "bbhr_stage",
		"fieldtype": "Select",
		"label": "Stage",
		"options": STAGES,
		"default": "Applied",
		"description": "Moves on its own as interview results are entered; HR can also set it.",
		"in_list_view": 1,
		"in_standard_filter": 1,
		"insert_after": "status",
	},
	{
		"fieldname": "bbhr_staff_type",
		"fieldtype": "Select",
		"label": "Staff Type",
		"options": "\nTeaching\nNon-Teaching",
		"description": "Teaching staff take a demo class; non-teaching staff go from the communication test to the offer.",
		"in_list_view": 1,
		"in_standard_filter": 1,
		"insert_after": "designation",
	},
	{"fieldname": "bbhr_application_tab", "fieldtype": "Tab Break", "label": "Personal", "insert_after": "bbhr_staff_type"},
	{"fieldname": "bbhr_fee_section", "fieldtype": "Section Break", "label": "Registration & Form Fee", "insert_after": "bbhr_application_tab"},
	{
		"fieldname": "bbhr_job_enquiry",
		"fieldtype": "Link",
		"label": "Job Enquiry",
		"options": "BB HR Job Enquiry",
		"read_only": 1,
		"no_copy": 1,
		"search_index": 1,
		"description": "Empty when the candidate applied directly.",
		"insert_after": "bbhr_fee_section",
	},
	{
		"fieldname": "bbhr_registration",
		"fieldtype": "Link",
		"label": "Job Registration",
		"options": "BB HR Job Registration",
		"read_only": 1,
		"no_copy": 1,
		"description": "The registration bill. Submitting it emails the application form link.",
		"insert_after": "bbhr_job_enquiry",
	},
	{
		"fieldname": "bbhr_form_sent_on",
		"fieldtype": "Datetime",
		"label": "Application Form Sent On",
		"read_only": 1,
		"no_copy": 1,
		"insert_after": "bbhr_registration",
	},
	{
		"fieldname": "bbhr_form_submitted_on",
		"fieldtype": "Datetime",
		"label": "Application Form Submitted On",
		"read_only": 1,
		"no_copy": 1,
		"in_standard_filter": 1,
		"insert_after": "bbhr_form_sent_on",
	},
	{
		"fieldname": "bbhr_form_key",
		"fieldtype": "Data",
		"label": "Application Form Key",
		"hidden": 1,
		"read_only": 1,
		"no_copy": 1,
		"insert_after": "bbhr_form_submitted_on",
	},
	{"fieldname": "bbhr_fee_col", "fieldtype": "Column Break", "insert_after": "bbhr_form_key"},
	{
		"fieldname": "bbhr_application_fee",
		"fieldtype": "Currency",
		"label": "Application Form Fee",
		"non_negative": 1,
		"description": "Taken from BB HR Settings; set by the Job Registration.",
		"insert_after": "bbhr_fee_col",
	},
	{
		"fieldname": "bbhr_fee_paid",
		"fieldtype": "Check",
		"label": "Fee Paid",
		"in_standard_filter": 1,
		"insert_after": "bbhr_application_fee",
	},
	{
		"fieldname": "bbhr_fee_payment_mode",
		"fieldtype": "Select",
		"label": "Payment Mode",
		"options": "\nCash\nUPI\nCard\nBank Transfer",
		"depends_on": "bbhr_fee_paid",
		"mandatory_depends_on": "bbhr_fee_paid",
		"insert_after": "bbhr_fee_paid",
	},
]

# ── Interview: HR communication test → MD (if overqualified) → demo class (teaching) ──
INTERVIEW_FIELDS = [
	{"fieldname": "bbhr_interview_tab", "fieldtype": "Tab Break", "label": "Interview", "insert_after": "bbhr_declaration"},
	{"fieldname": "bbhr_comm_section", "fieldtype": "Section Break", "label": "1. Communication Test (HR)", "insert_after": "bbhr_interview_tab"},
	{"fieldname": "bbhr_comm_date", "fieldtype": "Date", "label": "Test Date", "insert_after": "bbhr_comm_section"},
	{
		"fieldname": "bbhr_comm_result",
		"fieldtype": "Select",
		"label": "Result",
		"options": "\nSuitable\nNot Suitable\nOverqualified",
		"description": "Overqualified sends the candidate to the MD.",
		"insert_after": "bbhr_comm_date",
	},
	{"fieldname": "bbhr_comm_col", "fieldtype": "Column Break", "insert_after": "bbhr_comm_result"},
	{"fieldname": "bbhr_comm_remarks", "fieldtype": "Small Text", "label": "Remarks", "insert_after": "bbhr_comm_col"},
	{
		"fieldname": "bbhr_md_section",
		"fieldtype": "Section Break",
		"label": "2. MD Review",
		"depends_on": "eval:doc.bbhr_comm_result=='Overqualified' || doc.bbhr_md_decision",
		"insert_after": "bbhr_comm_remarks",
	},
	{
		"fieldname": "bbhr_md_decision",
		"fieldtype": "Select",
		"label": "MD Decision",
		"options": "\nApproved\nRejected",
		"insert_after": "bbhr_md_section",
	},
	{"fieldname": "bbhr_md_col", "fieldtype": "Column Break", "insert_after": "bbhr_md_decision"},
	{"fieldname": "bbhr_md_remarks", "fieldtype": "Small Text", "label": "MD Remarks", "insert_after": "bbhr_md_col"},
	{
		"fieldname": "bbhr_demo_section",
		"fieldtype": "Section Break",
		"label": "3. Demo Class (Teaching Staff)",
		"depends_on": "eval:doc.bbhr_staff_type=='Teaching'",
		"insert_after": "bbhr_md_remarks",
	},
	{"fieldname": "bbhr_demo_topic", "fieldtype": "Data", "label": "Topic Given", "insert_after": "bbhr_demo_section"},
	{"fieldname": "bbhr_demo_date", "fieldtype": "Date", "label": "Demo Date", "insert_after": "bbhr_demo_topic"},
	{"fieldname": "bbhr_demo_col", "fieldtype": "Column Break", "insert_after": "bbhr_demo_date"},
	{
		"fieldname": "bbhr_demo_result",
		"fieldtype": "Select",
		"label": "Demo Result",
		"options": "\nPassed\nNot Passed",
		"insert_after": "bbhr_demo_col",
	},
	{
		"fieldname": "bbhr_demo_panel",
		"fieldtype": "Table",
		"label": "Demo Class Panel",
		"options": "BB HR Demo Panel",
		"description": "Manager, Senior and HR watch the demo and rate it.",
		"insert_after": "bbhr_demo_result",
	},
]

# ── Joining kit on the Employee: items given and what the staff member has paid ──
EMPLOYEE_KIT_FIELDS = [
	{
		"fieldname": "bbhr_kit_section",
		"fieldtype": "Section Break",
		"label": "Joining Kit",
		"insert_after": "date_of_retirement",
	},
	{
		"fieldname": "bbhr_joining_type",
		"fieldtype": "Select",
		"label": "Joining Type",
		"options": JOINING_TYPES,
		"fetch_from": "job_applicant.bbhr_joining_type",
		"fetch_if_empty": 1,
		"description": "Picking it fills the kit list from BB HR Settings (when the list is empty).",
		"insert_after": "bbhr_kit_section",
	},
	{"fieldname": "bbhr_kit_col", "fieldtype": "Column Break", "insert_after": "bbhr_joining_type"},
	{
		"fieldname": "bbhr_kit_balance",
		"fieldtype": "Currency",
		"label": "Kit Amount Due",
		"read_only": 1,
		"description": "Paid by the staff member; not taken from salary.",
		"insert_after": "bbhr_kit_col",
	},
	{
		"fieldname": "bbhr_kit_items",
		"fieldtype": "Table",
		"label": "Kit Items",
		"options": "BB HR Kit Item",
		"insert_after": "bbhr_kit_balance",
	},
]


# ── Job Offer: what the BB offer letter prints (see print format "BB Offer Letter") ──
JOB_OFFER_FIELDS = [
	{"fieldname": "bbhr_letter_section", "fieldtype": "Section Break", "label": "Offer Letter", "insert_after": "company"},
	{
		"fieldname": "bbhr_candidate_address",
		"fieldtype": "Small Text",
		"label": "Candidate Address",
		"fetch_from": "job_applicant.bbhr_address",
		"fetch_if_empty": 1,
		"insert_after": "bbhr_letter_section",
	},
	{
		"fieldname": "bbhr_work_location",
		"fieldtype": "Data",
		"label": "Work Location",
		"description": "Defaults from BB HR Settings.",
		"insert_after": "bbhr_candidate_address",
	},
	{
		"fieldname": "bbhr_joining_date",
		"fieldtype": "Date",
		"label": "Tentative Joining Date",
		"fetch_from": "job_applicant.bbhr_joining_date",
		"fetch_if_empty": 1,
		"insert_after": "bbhr_work_location",
	},
	{"fieldname": "bbhr_letter_col", "fieldtype": "Column Break", "insert_after": "bbhr_joining_date"},
	{
		"fieldname": "bbhr_ctc",
		"fieldtype": "Currency",
		"label": "CTC Amount",
		"non_negative": 1,
		"description": "Filled from the applicant's Terms Offered (stipend for internship, else full / part time salary) when left empty.",
		"insert_after": "bbhr_letter_col",
	},
	{
		"fieldname": "bbhr_ctc_period",
		"fieldtype": "Select",
		"label": "CTC Period",
		"options": "per month\nper annum",
		"default": "per month",
		"insert_after": "bbhr_ctc",
	},
	{
		"fieldname": "bbhr_offer_expiry",
		"fieldtype": "Date",
		"label": "Offer Valid Until",
		"description": "Offer date + the days set in BB HR Settings, when left empty.",
		"insert_after": "bbhr_ctc_period",
	},
	{"fieldname": "bbhr_signatory_name", "fieldtype": "Data", "label": "Authorized Signatory Name", "insert_after": "bbhr_offer_expiry"},
	{
		"fieldname": "bbhr_signatory_designation",
		"fieldtype": "Data",
		"label": "Authorized Signatory Designation",
		"insert_after": "bbhr_signatory_name",
	},
]


RECRUITMENT_FIELDS = {
	"Job Offer": JOB_OFFER_FIELDS,
	"Job Applicant": [
		*REGISTRATION_FIELDS,
		# ── Application Form tab (what the applicant fills) ──
		{"fieldname": "bbhr_personal_section", "fieldtype": "Section Break", "label": "Personal Details", "insert_after": "bbhr_fee_payment_mode"},
		{"fieldname": "bbhr_date_of_birth", "fieldtype": "Date", "label": "Date of Birth", "insert_after": "bbhr_personal_section"},
		{
			"fieldname": "bbhr_age",
			"fieldtype": "Int",
			"label": "Age",
			"read_only": 1,
			"description": "Worked out from the date of birth.",
			"insert_after": "bbhr_date_of_birth",
		},
		{
			"fieldname": "bbhr_marital_status",
			"fieldtype": "Select",
			"label": "Marital Status",
			"options": "\nMarried\nUnmarried\nWidowed\nDivorced",
			"insert_after": "bbhr_age",
		},
		{"fieldname": "bbhr_personal_col", "fieldtype": "Column Break", "insert_after": "bbhr_marital_status"},
		{"fieldname": "bbhr_address", "fieldtype": "Small Text", "label": "Address", "insert_after": "bbhr_personal_col"},
		{
			"fieldname": "bbhr_contact_no_2",
			"fieldtype": "Data",
			"label": "Contact No.2",
			"options": "Phone",
			"insert_after": "bbhr_address",
		},
		{
			"fieldname": "bbhr_photo",
			"fieldtype": "Attach Image",
			"label": "Passport Photo",
			"insert_after": "bbhr_contact_no_2",
		},
		# School
		{"fieldname": "bbhr_school_section", "fieldtype": "Section Break", "label": "10th STD", "insert_after": "bbhr_photo"},
		*_school("bbhr_sslc", "10th", "bbhr_school_section"),
		{"fieldname": "bbhr_school_col", "fieldtype": "Column Break", "insert_after": "bbhr_sslc_year"},
		*_school("bbhr_hsc", "12th", "bbhr_school_col", stream=True),
		# UG / PG
		{"fieldname": "bbhr_degree_section", "fieldtype": "Section Break", "label": "UG", **_folds("bbhr_ug"), "insert_after": "bbhr_hsc_stream"},
		*_college("bbhr_ug", "UG", "bbhr_degree_section", UG_YEARS),
		{"fieldname": "bbhr_degree_col", "fieldtype": "Column Break", "insert_after": "bbhr_ug_year"},
		*_college("bbhr_pg", "PG", "bbhr_degree_col", TWO_YEARS),
		# B.Ed / M.Ed
		{
			"fieldname": "bbhr_teaching_section",
			"fieldtype": "Section Break",
			"label": "B.Ed",
			**_folds("bbhr_bed"),
			"insert_after": "bbhr_pg_year",
		},
		*_college("bbhr_bed", "B.Ed", "bbhr_teaching_section", TWO_YEARS),
		{"fieldname": "bbhr_teaching_col", "fieldtype": "Column Break", "insert_after": "bbhr_bed_year"},
		*_college("bbhr_med", "M.Ed / M.Phil / PhD", "bbhr_teaching_col", TWO_YEARS),
		# About
		{"fieldname": "bbhr_about_section", "fieldtype": "Section Break", "label": "Skills & About You", "insert_after": "bbhr_med_year"},
		{"fieldname": "bbhr_languages_known", "fieldtype": "Small Text", "label": "Languages Known", "insert_after": "bbhr_about_section"},
		{
			"fieldname": "bbhr_additional_skills",
			"fieldtype": "Small Text",
			"label": "Additional Course / Skills",
			"insert_after": "bbhr_languages_known",
		},
		{"fieldname": "bbhr_hobbies", "fieldtype": "Data", "label": "Hobbies", "insert_after": "bbhr_additional_skills"},
		{"fieldname": "bbhr_about_col", "fieldtype": "Column Break", "insert_after": "bbhr_hobbies"},
		{
			"fieldname": "bbhr_positive_point",
			"fieldtype": "Small Text",
			"label": "Positive Point About You",
			"insert_after": "bbhr_about_col",
		},
		# Experience: one row per job, for experienced candidates
		{
			"fieldname": "bbhr_experience_section",
			"fieldtype": "Section Break",
			"label": "Experience Details",
			"insert_after": "bbhr_positive_point",
		},
		{
			"fieldname": "bbhr_experience_type",
			"fieldtype": "Select",
			"label": "Fresher / Experienced",
			"options": "\nFresher\nExperienced",
			"in_standard_filter": 1,
			"insert_after": "bbhr_experience_section",
		},
		{
			"fieldname": "bbhr_experiences",
			"fieldtype": "Table",
			"label": "Work Experience",
			"options": "BB HR Applicant Experience",
			"depends_on": "eval:doc.bbhr_experience_type == 'Experienced'",
			"insert_after": "bbhr_experience_type",
		},
		# Replaced by the fields above; kept hidden so nothing stored in them is lost.
		*_hidden(
			"bbhr_experiences",
			("bbhr_positive_point_1", "Positive Point 1 (About you)"),
			("bbhr_positive_point_2", "Positive Point 2"),
			("bbhr_positive_point_3", "Positive Point 3"),
			("bbhr_exp_company", "Company / School / Institute Name"),
			("bbhr_exp_job_role", "Job Role"),
			("bbhr_exp_years", "Years of Experience"),
			("bbhr_exp_salary", "Salary"),
			("bbhr_exp_timing", "Timing"),
		),
		# Tabs, sections and columns placed by APPLICANT_FIELD_ORDER
		{"fieldname": "bbhr_education_tab", "fieldtype": "Tab Break", "label": "Education", "insert_after": "bbhr_photo"},
		{"fieldname": "bbhr_hsc_section", "fieldtype": "Section Break", "label": "12th STD", "insert_after": "bbhr_sslc_year"},
		{
			"fieldname": "bbhr_pg_section",
			"fieldtype": "Section Break",
			"label": "PG",
			**_folds("bbhr_pg"),
			"insert_after": "bbhr_ug_year",
		},
		{
			"fieldname": "bbhr_med_section",
			"fieldtype": "Section Break",
			"label": "M.Ed / M.Phil / PhD",
			**_folds("bbhr_med"),
			"insert_after": "bbhr_bed_year",
		},
		{"fieldname": "bbhr_experience_tab", "fieldtype": "Tab Break", "label": "Experience", "insert_after": "bbhr_positive_point"},
		*[
			{"fieldname": fieldname, "fieldtype": "Column Break", "insert_after": after}
			for fieldname, after in (
				("bbhr_form_col", "bbhr_fee_payment_mode"),
				("bbhr_photo_col", "bbhr_contact_no_2"),
				("bbhr_sslc_col_2", "bbhr_sslc_out_of"),
				("bbhr_hsc_col", "bbhr_hsc_medium"),
				("bbhr_hsc_col_2", "bbhr_hsc_out_of"),
				("bbhr_ug_col_2", "bbhr_ug_timing"),
				("bbhr_pg_col", "bbhr_pg_course"),
				("bbhr_pg_col_2", "bbhr_pg_timing"),
				("bbhr_bed_col_2", "bbhr_bed_timing"),
				("bbhr_med_col", "bbhr_med_course"),
				("bbhr_med_col_2", "bbhr_med_timing"),
				("bbhr_other_col", "bbhr_medical_problems"),
			)
		],
		# Declaration
		{"fieldname": "bbhr_other_section", "fieldtype": "Section Break", "label": "Other Details", "insert_after": "bbhr_exp_timing"},
		{
			"fieldname": "bbhr_medical_problems",
			"fieldtype": "Small Text",
			"label": "List any medical problems you have",
			"insert_after": "bbhr_other_section",
		},
		{"fieldname": "bbhr_referred_by", "fieldtype": "Data", "label": "Referred By", "insert_after": "bbhr_medical_problems"},
		{
			"fieldname": "bbhr_declaration",
			"fieldtype": "Check",
			"label": "I certify that all answers given herein are true and complete to the best of my knowledge.",
			"insert_after": "bbhr_referred_by",
		},
		# ── Office Use tab (HR only; not on the web form) ──
		*INTERVIEW_FIELDS,
		{"fieldname": "bbhr_office_tab", "fieldtype": "Tab Break", "label": "Office Use", "insert_after": "bbhr_demo_panel"},
		{"fieldname": "bbhr_assessment_section", "fieldtype": "Section Break", "label": "Assessment", "insert_after": "bbhr_office_tab"},
		{"fieldname": "bbhr_skill_name", "fieldtype": "Data", "label": "Skill", "insert_after": "bbhr_assessment_section"},
		{"fieldname": "bbhr_skill_rating", "fieldtype": "Select", "label": "Skill Rating", "options": RATING, "insert_after": "bbhr_skill_name"},
		{"fieldname": "bbhr_reading_skill", "fieldtype": "Select", "label": "Reading Skill", "options": RATING, "insert_after": "bbhr_skill_rating"},
		{"fieldname": "bbhr_assessment_col", "fieldtype": "Column Break", "insert_after": "bbhr_reading_skill"},
		{
			"fieldname": "bbhr_selection",
			"fieldtype": "Select",
			"label": "Selection",
			"options": "\nSelected\nWaiting List\nNot Selected",
			"description": "Sets the applicant's Status: Selected → Accepted, Waiting List → Hold, Not Selected → Rejected.",
			"in_list_view": 1,
			"in_standard_filter": 1,
			"insert_after": "bbhr_assessment_col",
		},
		# Terms: the joining type decides whether internship or salary terms are asked.
		{"fieldname": "bbhr_terms_section", "fieldtype": "Section Break", "label": "Terms Offered", "insert_after": "bbhr_selection"},
		{
			"fieldname": "bbhr_joining_type",
			"fieldtype": "Select",
			"label": "Joining As",
			"options": JOINING_TYPES,
			"description": "Choose this first: the terms to fill appear below. It also decides the joining kit.",
			"insert_after": "bbhr_terms_section",
		},
		{"fieldname": "bbhr_joining_job_role", "fieldtype": "Data", "label": "Job Role", "insert_after": "bbhr_joining_type"},
		{"fieldname": "bbhr_terms_col", "fieldtype": "Column Break", "insert_after": "bbhr_joining_job_role"},
		{"fieldname": "bbhr_joining_date", "fieldtype": "Date", "label": "Joining Date", "insert_after": "bbhr_terms_col"},
		{
			"fieldname": "bbhr_office_timing",
			"fieldtype": "Data",
			"label": "Working Hours",
			"description": "e.g. 9 AM to 6 PM",
			"insert_after": "bbhr_joining_date",
		},
		{
			"fieldname": "bbhr_internship_section",
			"fieldtype": "Section Break",
			"label": "Internship Terms",
			"depends_on": "eval:doc.bbhr_joining_type == 'Internship' || doc.bbhr_internship_duration || doc.bbhr_internship_stipend",
			"insert_after": "bbhr_office_timing",
		},
		{
			"fieldname": "bbhr_internship_duration",
			"fieldtype": "Data",
			"label": "Duration",
			"description": "e.g. 3 months",
			"insert_after": "bbhr_internship_section",
		},
		{"fieldname": "bbhr_internship_col", "fieldtype": "Column Break", "insert_after": "bbhr_internship_duration"},
		{
			"fieldname": "bbhr_internship_stipend",
			"fieldtype": "Currency",
			"label": "Stipend Amount",
			"insert_after": "bbhr_internship_col",
		},
		{
			"fieldname": "bbhr_salary_section",
			"fieldtype": "Section Break",
			"label": "Salary Terms",
			"description": "Fill the one that applies.",
			"depends_on": "eval:doc.bbhr_joining_type == 'Permanent' || doc.bbhr_full_time_salary || doc.bbhr_part_time_salary",
			"insert_after": "bbhr_internship_stipend",
		},
		{"fieldname": "bbhr_full_time_salary", "fieldtype": "Currency", "label": "Full Time Salary", "insert_after": "bbhr_salary_section"},
		{"fieldname": "bbhr_salary_col", "fieldtype": "Column Break", "insert_after": "bbhr_full_time_salary"},
		{"fieldname": "bbhr_part_time_salary", "fieldtype": "Currency", "label": "Part Time Salary", "insert_after": "bbhr_salary_col"},
	],
	"Employee": EMPLOYEE_KIT_FIELDS,
}


# The Job Applicant form, top to bottom (standard fields included).
APPLICANT_FIELD_ORDER = """
details_section applicant_name phone_number email_id
	column_break_3 job_title designation bbhr_staff_type
	column_break_enue status bbhr_stage applicant_rating
bbhr_fee_section bbhr_job_enquiry bbhr_registration
	bbhr_fee_col bbhr_application_fee bbhr_fee_paid bbhr_fee_payment_mode
	bbhr_form_col bbhr_form_sent_on bbhr_form_submitted_on bbhr_form_key
source_and_rating_section source source_name
	column_break_13 employee_referral bbhr_referred_by

bbhr_application_tab
bbhr_personal_section bbhr_date_of_birth bbhr_age bbhr_marital_status
	bbhr_personal_col bbhr_contact_no_2 bbhr_address country
	bbhr_photo_col bbhr_photo
bbhr_about_section bbhr_languages_known bbhr_hobbies
	bbhr_about_col bbhr_additional_skills bbhr_positive_point
section_break_6 resume_attachment resume_link resume_preview_html open_resume_button cover_letter notes
bbhr_other_section bbhr_medical_problems
	bbhr_other_col bbhr_declaration

bbhr_education_tab
bbhr_school_section bbhr_sslc_school bbhr_sslc_medium bbhr_sslc_year
	bbhr_school_col bbhr_sslc_mark bbhr_sslc_out_of
	bbhr_sslc_col_2 bbhr_sslc_percentage bbhr_sslc_centum
bbhr_hsc_section bbhr_hsc_school bbhr_hsc_medium bbhr_hsc_year bbhr_hsc_stream
	bbhr_hsc_col bbhr_hsc_mark bbhr_hsc_out_of
	bbhr_hsc_col_2 bbhr_hsc_percentage bbhr_hsc_centum
bbhr_degree_section bbhr_ug_college bbhr_ug_course
	bbhr_degree_col bbhr_ug_year bbhr_ug_timing
	bbhr_ug_col_2 bbhr_ug_cgpa bbhr_ug_percentage
bbhr_pg_section bbhr_pg_college bbhr_pg_course
	bbhr_pg_col bbhr_pg_year bbhr_pg_timing
	bbhr_pg_col_2 bbhr_pg_cgpa bbhr_pg_percentage
bbhr_teaching_section bbhr_bed_college bbhr_bed_course
	bbhr_teaching_col bbhr_bed_year bbhr_bed_timing
	bbhr_bed_col_2 bbhr_bed_cgpa bbhr_bed_percentage
bbhr_med_section bbhr_med_college bbhr_med_course
	bbhr_med_col bbhr_med_year bbhr_med_timing
	bbhr_med_col_2 bbhr_med_cgpa bbhr_med_percentage

bbhr_experience_tab
bbhr_experience_section bbhr_experience_type bbhr_experiences
	bbhr_positive_point_1 bbhr_positive_point_2 bbhr_positive_point_3
	bbhr_exp_company bbhr_exp_job_role bbhr_exp_years bbhr_exp_salary bbhr_exp_timing

bbhr_interview_tab
bbhr_comm_section bbhr_comm_date bbhr_comm_result
	bbhr_comm_col bbhr_comm_remarks
bbhr_md_section bbhr_md_decision
	bbhr_md_col bbhr_md_remarks
bbhr_demo_section bbhr_demo_topic bbhr_demo_date
	bbhr_demo_col bbhr_demo_result bbhr_demo_panel

bbhr_office_tab
bbhr_assessment_section bbhr_skill_name bbhr_skill_rating bbhr_reading_skill
	bbhr_assessment_col bbhr_selection
bbhr_terms_section bbhr_joining_type bbhr_joining_job_role
	bbhr_terms_col bbhr_joining_date bbhr_office_timing
bbhr_internship_section bbhr_internship_duration
	bbhr_internship_col bbhr_internship_stipend
bbhr_salary_section bbhr_full_time_salary
	bbhr_salary_col bbhr_part_time_salary

salary_expectation_tab currency
	column_break_18 lower_range upper_range
""".split()


def arrange_applicant_form():
	"""Only the first time, so an order HR sets in Customize Form is kept."""
	if frappe.db.exists("Property Setter", {"doc_type": "Job Applicant", "property": "field_order"}):
		return
	make_property_setter(
		"Job Applicant",
		None,
		"field_order",
		frappe.as_json(APPLICANT_FIELD_ORDER, indent=None),
		"Data",
		for_doctype=True,
		validate_fields_for_doctype=False,
	)


OFFER_LETTER_FORMAT = "BB Offer Letter"


OFFER_SETTING_DEFAULTS = {
	"offer_signatory_designation": "HR Manager",
	"offer_validity_days": 7,
	"offer_work_location": "MGR Nagar, Chennai",
}


def setup():
	create_custom_fields(RECRUITMENT_FIELDS, update=True)
	arrange_applicant_form()
	for field, value in OFFER_SETTING_DEFAULTS.items():
		if frappe.db.get_single_value("BB HR Settings", field) in (None, ""):
			frappe.db.set_single_value("BB HR Settings", field, value)
	# Only the first time, so HR can pick another default later.
	if frappe.db.exists("Print Format", OFFER_LETTER_FORMAT) and not frappe.db.exists(
		"Property Setter", {"doc_type": "Job Offer", "property": "default_print_format"}
	):
		make_property_setter(
			"Job Offer", None, "default_print_format", OFFER_LETTER_FORMAT, "Data", for_doctype=True, validate_fields_for_doctype=False
		)


# ── Recruitment Desk workspace ──
# HRMS ships "Recruitment" as a standard workspace and re-syncs it on update,
# so the page is rebuilt here on every migrate.

IN_PROGRESS = ["Communication Test", "MD Review", "Demo Class"]

WORKSPACE_SHORTCUTS = [
	# Its click asks for the candidate's email (recruitment_flow/flow.js); the URL is only a fallback.
	{"label": "Send Job Enquiry Form", "type": "URL", "url": "/app/bb-hr-job-enquiry", "color": "Blue"},
	{
		"label": "Enquiries",
		"type": "DocType",
		"link_to": "BB HR Job Enquiry",
		"doc_view": "List",
		"stats_filter": '{"status": ["=", "New"]}',
		"format": "{} New",
		"color": "Orange",
	},
	{
		"label": "Job Applicant",
		"type": "DocType",
		"link_to": "Job Applicant",
		"doc_view": "List",
		"format": "{} Total",
		"color": "Cyan",
	},
	{
		"label": "In Interview",
		"type": "DocType",
		"link_to": "Job Applicant",
		"doc_view": "List",
		"stats_filter": '{"bbhr_stage": ["in", %s]}' % frappe.as_json(IN_PROGRESS, indent=None),
		"format": "{} In Progress",
		"color": "Yellow",
	},
	{
		"label": "Ready for Offer",
		"type": "DocType",
		"link_to": "Job Applicant",
		"doc_view": "List",
		"stats_filter": '{"bbhr_stage": ["=", "Offer"]}',
		"format": "{} Waiting",
		"color": "Green",
	},
	{
		"label": "Registered",
		"type": "DocType",
		"link_to": "Job Applicant",
		"doc_view": "List",
		"stats_filter": '{"bbhr_stage": ["=", "Registered"]}',
		"format": "{} Registered",
		"color": "Purple",
	},
	{"label": "Job Registrations", "type": "DocType", "link_to": "BB HR Job Registration", "doc_view": "List", "color": "Pink"},
	{"label": "Job Offer", "type": "DocType", "link_to": "Job Offer", "doc_view": "List", "color": "Grey"},
	{"label": "Kit & Dues", "type": "Report", "link_to": "BB HR Kit Dues", "report_ref_doctype": "Employee", "color": "Red"},
]

WORKSPACE_CARDS = {
	"Hiring": [
		("Job Opening", "DocType"),
		("BB HR Job Enquiry", "DocType"),
		("BB HR Job Registration", "DocType"),
		("Job Applicant", "DocType"),
		("Job Offer", "DocType"),
		("Appointment Letter", "DocType"),
	],
	"Joining": [
		("Employee Onboarding", "DocType"),
		("Employee", "DocType"),
		("Appointment Letter Template", "DocType"),
		("BB HR Settings", "DocType"),
	],
	"Reports": [
		("BB HR Kit Dues", "Report"),
		("Recruitment Analytics", "Report"),
	],
}
FLOW_BLOCK = "Recruitment Flow"
FLOW_DIR = os.path.join(os.path.dirname(__file__), "recruitment_flow")


def build_flow_block():
	"""The step-by-step flow diagram at the top of the page, kept in recruitment_flow/."""

	def read(name):
		with open(os.path.join(FLOW_DIR, name)) as f:
			return f.read()

	if frappe.db.exists("Custom HTML Block", FLOW_BLOCK):
		block = frappe.get_doc("Custom HTML Block", FLOW_BLOCK)
	else:
		block = frappe.new_doc("Custom HTML Block")
		block.name = block.__newname = FLOW_BLOCK
	block.update({"html": read("flow.html"), "style": read("flow.css"), "script": read("flow.js"), "private": 0})
	block.save(ignore_permissions=True)


CARD_LABELS = {"BB HR Job Enquiry": "Job Enquiry", "BB HR Job Registration": "Job Registration", "BB HR Settings": "Form Fee & Kit Settings", "BB HR Kit Dues": "Kit & Dues"}


def build_workspace():
	if not frappe.db.exists("Workspace", "Recruitment"):
		return
	ws = frappe.get_doc("Workspace", "Recruitment")
	for table in ("links", "shortcuts", "charts", "number_cards", "quick_lists", "custom_blocks", "roles"):
		ws.set(table, [])

	for row in WORKSPACE_SHORTCUTS:
		ws.append("shortcuts", row)
	for card, links in WORKSPACE_CARDS.items():
		ws.append("links", {"type": "Card Break", "label": card, "link_count": len(links)})
		for link_to, link_type in links:
			ws.append(
				"links",
				{
					"type": "Link",
					"label": CARD_LABELS.get(link_to, link_to),
					"link_type": link_type,
					"link_to": link_to,
					"is_query_report": 1 if link_type == "Report" else 0,
				},
			)
	for role in ("HR Manager", "HR User", "System Manager"):
		ws.append("roles", {"role": role})
	build_flow_block()
	ws.append("custom_blocks", {"custom_block_name": FLOW_BLOCK, "label": FLOW_BLOCK})

	blocks = [
		{"type": "custom_block", "data": {"custom_block_name": FLOW_BLOCK, "col": 12}},
		{"type": "spacer", "data": {"col": 12}},
		{"type": "header", "data": {"text": '<span class="h4"><b>Recruitment</b></span>', "col": 12}},
	]
	blocks += [{"type": "shortcut", "data": {"shortcut_name": s["label"], "col": 4}} for s in WORKSPACE_SHORTCUTS]
	blocks.append({"type": "spacer", "data": {"col": 12}})
	blocks += [{"type": "card", "data": {"card_name": card, "col": 4}} for card in WORKSPACE_CARDS]
	ws.content = frappe.as_json(blocks, indent=None)
	ws.update({"parent_page": "", "is_hidden": 0, "public": 1})

	# A standard HRMS page: never export it to JSON in developer mode.
	in_patch = frappe.flags.in_patch
	frappe.flags.in_patch = True
	try:
		ws.save(ignore_permissions=True)
	finally:
		frappe.flags.in_patch = in_patch
