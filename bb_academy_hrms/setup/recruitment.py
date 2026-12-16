"""BB Academy's paper job application form, as custom fields on HRMS's Job Applicant.

Job Applicant is kept (not a new doctype) because Interview, Job Offer,
Appointment Letter and Employee Onboarding all link to it. Name, Contact No.1
and Email Id are the standard applicant_name, phone_number and email_id fields.
The public form is the "bb-job-application" web form (/apply).
"""

from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

MEDIUM = "\nEnglish\nTamil"
RATING = "\nPerfect\nOk\nNot Ok"


def _school(prefix, title, after):
	"""10th / 12th STD block: school, medium, mark, percentage, centum."""
	return [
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
			"fieldname": f"{prefix}_percentage",
			"fieldtype": "Percent",
			"label": f"{title} Percentage (%)",
			"insert_after": f"{prefix}_mark",
		},
		{
			"fieldname": f"{prefix}_centum",
			"fieldtype": "Data",
			"label": f"{title} Centum In",
			"description": "Subjects with 100 marks, if any.",
			"insert_after": f"{prefix}_percentage",
		},
	]


def _college(prefix, title, after):
	"""UG / PG / B.Ed / M.Ed block: college, course, percentage, timing."""
	return [
		{"fieldname": f"{prefix}_college", "fieldtype": "Data", "label": f"{title} College Name", "insert_after": after},
		{
			"fieldname": f"{prefix}_course",
			"fieldtype": "Data",
			"label": f"{title} Course & Department",
			"insert_after": f"{prefix}_college",
		},
		{
			"fieldname": f"{prefix}_percentage",
			"fieldtype": "Percent",
			"label": f"{title} Percentage (%)",
			"insert_after": f"{prefix}_course",
		},
		{
			"fieldname": f"{prefix}_timing",
			"fieldtype": "Data",
			"label": f"{title} College Timing",
			"insert_after": f"{prefix}_percentage",
		},
	]


JOB_APPLICANT_FIELDS = {
	"Job Applicant": [
		# ── Application Form tab (what the applicant fills) ──
		{"fieldname": "bbhr_application_tab", "fieldtype": "Tab Break", "label": "Application Form", "insert_after": "designation"},
		{"fieldname": "bbhr_personal_section", "fieldtype": "Section Break", "label": "Personal Details", "insert_after": "bbhr_application_tab"},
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
		{"fieldname": "bbhr_school_section", "fieldtype": "Section Break", "label": "10th / 12th STD", "insert_after": "bbhr_photo"},
		*_school("bbhr_sslc", "10th", "bbhr_school_section"),
		{"fieldname": "bbhr_school_col", "fieldtype": "Column Break", "insert_after": "bbhr_sslc_centum"},
		*_school("bbhr_hsc", "12th", "bbhr_school_col"),
		# UG / PG
		{"fieldname": "bbhr_degree_section", "fieldtype": "Section Break", "label": "UG / PG", "insert_after": "bbhr_hsc_centum"},
		*_college("bbhr_ug", "UG", "bbhr_degree_section"),
		{"fieldname": "bbhr_degree_col", "fieldtype": "Column Break", "insert_after": "bbhr_ug_timing"},
		*_college("bbhr_pg", "PG", "bbhr_degree_col"),
		# B.Ed / M.Ed
		{
			"fieldname": "bbhr_teaching_section",
			"fieldtype": "Section Break",
			"label": "B.Ed / M.Ed / M.Phil / PhD",
			"insert_after": "bbhr_pg_timing",
		},
		*_college("bbhr_bed", "B.Ed", "bbhr_teaching_section"),
		{"fieldname": "bbhr_teaching_col", "fieldtype": "Column Break", "insert_after": "bbhr_bed_timing"},
		*_college("bbhr_med", "M.Ed / M.Phil / PhD", "bbhr_teaching_col"),
		# About
		{"fieldname": "bbhr_about_section", "fieldtype": "Section Break", "label": "Skills & About You", "insert_after": "bbhr_med_timing"},
		{"fieldname": "bbhr_languages_known", "fieldtype": "Data", "label": "Language Known", "insert_after": "bbhr_about_section"},
		{
			"fieldname": "bbhr_additional_skills",
			"fieldtype": "Small Text",
			"label": "Additional Course / Skills",
			"insert_after": "bbhr_languages_known",
		},
		{"fieldname": "bbhr_hobbies", "fieldtype": "Data", "label": "Hobbies", "insert_after": "bbhr_additional_skills"},
		{"fieldname": "bbhr_about_col", "fieldtype": "Column Break", "insert_after": "bbhr_hobbies"},
		{
			"fieldname": "bbhr_positive_point_1",
			"fieldtype": "Data",
			"label": "Positive Point 1 (About you)",
			"insert_after": "bbhr_about_col",
		},
		{"fieldname": "bbhr_positive_point_2", "fieldtype": "Data", "label": "Positive Point 2", "insert_after": "bbhr_positive_point_1"},
		{"fieldname": "bbhr_positive_point_3", "fieldtype": "Data", "label": "Positive Point 3", "insert_after": "bbhr_positive_point_2"},
		# Experience
		{
			"fieldname": "bbhr_experience_section",
			"fieldtype": "Section Break",
			"label": "Experience Details",
			"insert_after": "bbhr_positive_point_3",
		},
		{
			"fieldname": "bbhr_exp_company",
			"fieldtype": "Data",
			"label": "Company / School / Institute Name",
			"insert_after": "bbhr_experience_section",
		},
		{"fieldname": "bbhr_exp_job_role", "fieldtype": "Data", "label": "Job Role", "insert_after": "bbhr_exp_company"},
		{"fieldname": "bbhr_exp_years", "fieldtype": "Data", "label": "Years of Experience", "insert_after": "bbhr_exp_job_role"},
		{"fieldname": "bbhr_experience_col", "fieldtype": "Column Break", "insert_after": "bbhr_exp_years"},
		{"fieldname": "bbhr_exp_salary", "fieldtype": "Data", "label": "Salary", "insert_after": "bbhr_experience_col"},
		{"fieldname": "bbhr_exp_timing", "fieldtype": "Data", "label": "Timing", "insert_after": "bbhr_exp_salary"},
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
		{"fieldname": "bbhr_office_tab", "fieldtype": "Tab Break", "label": "Office Use", "insert_after": "bbhr_declaration"},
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
		{"fieldname": "bbhr_terms_section", "fieldtype": "Section Break", "label": "Terms Offered", "insert_after": "bbhr_selection"},
		{"fieldname": "bbhr_office_timing", "fieldtype": "Data", "label": "Timing", "insert_after": "bbhr_terms_section"},
		{"fieldname": "bbhr_internship_duration", "fieldtype": "Data", "label": "Internship Duration", "insert_after": "bbhr_office_timing"},
		{
			"fieldname": "bbhr_internship_stipend",
			"fieldtype": "Currency",
			"label": "Internship Stipend Amount",
			"insert_after": "bbhr_internship_duration",
		},
		{"fieldname": "bbhr_terms_col", "fieldtype": "Column Break", "insert_after": "bbhr_internship_stipend"},
		{"fieldname": "bbhr_part_time_salary", "fieldtype": "Currency", "label": "Part Time Job Salary", "insert_after": "bbhr_terms_col"},
		{"fieldname": "bbhr_full_time_salary", "fieldtype": "Currency", "label": "Full Time Job Salary", "insert_after": "bbhr_part_time_salary"},
		{"fieldname": "bbhr_joining_date", "fieldtype": "Date", "label": "Joining Date", "insert_after": "bbhr_full_time_salary"},
		{"fieldname": "bbhr_joining_job_role", "fieldtype": "Data", "label": "Joining Job Role", "insert_after": "bbhr_joining_date"},
	],
}


def setup():
	create_custom_fields(JOB_APPLICANT_FIELDS, update=True)
