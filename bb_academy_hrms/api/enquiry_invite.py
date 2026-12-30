"""Send Job Enquiry: HR emails a candidate the link to the public form, from the Job Enquiry list."""

import frappe
from frappe import _
from frappe.utils import escape_html, get_url, validate_email_address

ENQUIRY_ROUTE = "/job-enquiry"


@frappe.whitelist(methods=["POST"])
def send_enquiry_link(email: str, applicant_name: str | None = None):
	"""Email the Job Enquiry form's link to one candidate."""
	frappe.has_permission("BB HR Job Enquiry", "create", throw=True)

	email = (email or "").strip().lower()
	if "," in email or not validate_email_address(email):
		frappe.throw(_("Please enter one valid email address."))
	# The form takes one enquiry per email, so the link would be of no use to them.
	for doctype in ("BB HR Job Enquiry", "Job Applicant"):
		existing = frappe.db.get_value(doctype, {"email_id": email}, "name")
		if existing:
			frappe.throw(
				_("{0} already has a {1}: {2}").format(escape_html(email), _(doctype), frappe.utils.get_link_to_form(doctype, existing)),
				title=_("Already Received"),
			)

	name = " ".join((applicant_name or "").split())[:140]
	frappe.sendmail(
		recipients=[email],
		subject=_("BB Academy: Job Enquiry Form"),
		message=_message(name, get_url(ENQUIRY_ROUTE)),
	)
	return email


def _message(name, url):
	greeting = _("Dear {0},").format(escape_html(name)) if name else _("Hello,")
	return f"""
<div style="font-family:Arial,Helvetica,sans-serif;max-width:560px;margin:auto;color:#0f172a">
  <div style="background:#0b1f3a;padding:18px 20px;border-radius:10px 10px 0 0">
    <div style="color:#fbbf24;font-size:20px;font-weight:700;letter-spacing:.5px">BB ACADEMY</div>
    <div style="color:#fff;font-size:13px">{_("Job Enquiry Form")}</div>
  </div>
  <div style="border:1px solid #e2e8f0;border-top:0;padding:20px;border-radius:0 0 10px 10px">
    <p style="margin:0 0 12px">{greeting}</p>
    <p style="margin:0 0 12px">{_("Thank you for your interest in working with BB Academy. Please fill in our job enquiry form using the button below. It takes about 2 minutes.")}</p>
    <p style="margin:0 0 16px">{_("Please keep your marks or CGPA and your year of passing ready. You can also upload your resume.")}</p>
    <p style="text-align:center;margin:22px 0">
      <a href="{url}" style="background:#fbbf24;color:#0b1f3a;text-decoration:none;font-weight:700;padding:12px 26px;border-radius:8px;display:inline-block">{_("Fill Job Enquiry Form")}</a>
    </p>
    <p style="margin:0;font-size:12px;color:#64748b">{_("If the button does not work, open:")}<br><a href="{url}">{url}</a></p>
    <p style="margin:18px 0 0">{_("Regards,")}<br><b>{_("HR Team, Black Building (BB) Academy Pvt. Ltd.")}</b><br>
    <span style="font-size:12px;color:#64748b">No. 25/10, Vivekananda Street, MGR Nagar, Chennai - 600078 · 7904509575, 9344107040</span></p>
  </div>
</div>"""
