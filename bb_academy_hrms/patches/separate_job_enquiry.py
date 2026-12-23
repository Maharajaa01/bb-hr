"""Move enquiry details off Job Applicant into their own BB HR Job Enquiry records.

Only the Custom Fields are removed from Job Applicant; Frappe keeps the
database columns, so the original values are not lost.
"""

import frappe

from bb_academy_hrms.bb_academy_hrms.doctype.bb_hr_job_enquiry.bb_hr_job_enquiry import APPLICANT_FIELDS
from bb_academy_hrms.setup import recruitment

# Fields that now live on the enquiry only: enquiry field → old Job Applicant field.
MOVED_FIELDS = {
	"current_status": "bbhr_current_status",
	"qualifications": "bbhr_qualifications",
	"referral_source": "bbhr_referral_source",
	"referral_platform": "bbhr_referral_platform",
	"referral_name": "bbhr_referral_name",
	"referral_detail": "bbhr_referral_detail",
	"enquiry_date": "bbhr_enquiry_date",
	"given_brochure": "bbhr_given_brochure",
	"given_calendar": "bbhr_given_calendar",
	"given_visiting_card": "bbhr_given_visiting_card",
	"given_pen": "bbhr_given_pen",
	"given_job_poster": "bbhr_given_job_poster",
	"given_admission_poster": "bbhr_given_admission_poster",
	"status_sent": "bbhr_status_sent",
	"status_views": "bbhr_status_views",
	"gift_given": "bbhr_gift_given",
}
OLD_LAYOUT = (
	"bbhr_enquiry_tab",
	"bbhr_enquiry_section",
	"bbhr_enquiry_col",
	"bbhr_given_section",
	"bbhr_given_col",
	"bbhr_status_section",
	"bbhr_status_col",
)


def execute():
	frappe.reload_doc("bb_academy_hrms", "doctype", "bb_hr_job_enquiry")
	frappe.reload_doc("bb_academy_hrms", "doctype", "bb_hr_job_registration")
	recruitment.setup()

	if frappe.db.has_column("Job Applicant", "bbhr_qualifications"):
		create_enquiries()
	frappe.db.set_value("Job Applicant", {"bbhr_stage": "Enquiry"}, "bbhr_stage", "Applied", update_modified=False)

	for fieldname in (*MOVED_FIELDS.values(), *OLD_LAYOUT):
		name = frappe.db.get_value("Custom Field", {"dt": "Job Applicant", "fieldname": fieldname})
		if name:
			frappe.delete_doc("Custom Field", name, force=True, ignore_permissions=True)
	frappe.clear_cache(doctype="Job Applicant")


def create_enquiries():
	# Read with SQL: the moved fields may already be gone from the meta.
	applicants = frappe.db.sql(
		"""select * from `tabJob Applicant`
		where ifnull(bbhr_qualifications, '') != '' and ifnull(bbhr_job_enquiry, '') = ''
		order by creation""",
		as_dict=True,
	)
	for applicant in applicants:
		enquiry = frappe.new_doc("BB HR Job Enquiry")
		for target, source in {**APPLICANT_FIELDS, **MOVED_FIELDS}.items():
			if applicant.get(source):
				enquiry.set(target, applicant.get(source))
		for prefix in ("bbhr_bed", "bbhr_med"):
			if applicant.get(f"{prefix}_course") in ("B.Ed", "M.Ed", "M.Phil"):
				enquiry.teaching_degree = applicant.get(f"{prefix}_course")
				enquiry.teaching_year = applicant.get(f"{prefix}_year")
		enquiry.flags.ignore_mandatory = True
		enquiry.insert(ignore_permissions=True)

		frappe.db.set_value("Job Applicant", applicant.name, "bbhr_job_enquiry", enquiry.name, update_modified=False)
		frappe.db.set_value(
			"BB HR Job Registration", {"job_applicant": applicant.name}, "job_enquiry", enquiry.name, update_modified=False
		)
		enquiry.save(ignore_permissions=True)  # status follows its registration
		enquiry.db_set("creation", applicant.creation, update_modified=False)
