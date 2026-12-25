"""Public Job Enquiry form (/job-enquiry): shared on social media and WhatsApp.

Submits to bb_academy_hrms.api.recruitment.submit_enquiry.
"""

from frappe import _
from frappe.utils import add_years, getdate, today

from bb_academy_hrms.api.recruitment import HSC_GROUPS
from bb_academy_hrms.www.job_application_form import page_context

no_cache = 1
sitemap = 1


def get_context(context):
	page_context(context)
	now = getdate(today())
	context.hsc_groups = HSC_GROUPS
	context.years = list(range(now.year + 1, now.year - 46, -1))
	context.degree_years = list(range(now.year + 5, now.year - 46, -1))
	context.max_dob = add_years(now, -15).isoformat()
	context.min_dob = add_years(now, -80).isoformat()
	context.messages = {
		"years": _("years"),
		"fix": _("Please fill or correct these fields:"),
		# Names for the error list (in page order); hints are added when a value is there but wrong.
		"f": {
			"name": _("Name"),
			"name_hint": _("enter your full name"),
			"phone": _("Mobile No"),
			"phone_hint": _("enter a valid 10-digit number"),
			"dob": _("Date of Birth"),
			"email": _("Email"),
			"email_hint": _("enter a valid email address"),
			"address": _("Address"),
			"address_hint": _("enter your full address and city"),
			"marital": _("Marital Status"),
			"status": _("Current Status"),
			"ref": _("How Did You Hear About Us?"),
			"platform": _("Social Media Platform"),
			"emp_status": _("Present or Past Working Employee"),
			"quals": _("Educational Qualification (select at least one)"),
			"degree": _("B.Ed / M.Ed / M.Phil: Select Degree"),
			"other": _("{0}: Enter your course"),
			"college_start": _("College Start Time"),
			"college_end": _("College End Time"),
			"reach_home": _("Time to reach home"),
		},
		"too_big": _("Resume must be 5 MB or smaller."),
		"thanks": _("Thank you, {0}!"),
		"deg_status": _("Status"),
		"deg_year": _("Year of Passing"),
		"deg_expected": _("Expected Year"),
		"other_course": _("Other course"),
		"q_first": _("Please complete {0} before choosing the next qualification:"),
		"q_card_first": _("Please complete {0} first"),
		"q_card_err": _("Please fill the required {0} details"),
		"q_select": _("Please select {0}"),
		"q_enter": _("Please enter {0}"),
		"t_end_after": _("Must be after College Start Time"),
		"t_home_after": _("Cannot be before College End Time"),
		"t_end_after_full": _("College End Time (must be after College Start Time)"),
		"t_home_after_full": _("Time to reach home (cannot be before College End Time)"),
	}
	return context
