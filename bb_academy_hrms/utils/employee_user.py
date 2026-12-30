"""A new Employee must have an email, and gets a login User created and linked automatically.

Runs as the Employee `validate` doc event, after the ERPNext controller has set
employee_name and prefered_email. The User is created before the Employee is
written, so the link validates; if the Employee then fails to save, the request
rolls back and the User goes with it. ERPNext's Employee.on_update then adds the
Employee role and copies name, birth date, gender and photo to the User.
"""

import frappe
from frappe import _
from frappe.utils import validate_email_address


def employee_validate(doc, method=None):
	if not doc.is_new():
		return

	email = _login_email(doc)
	if not email:
		frappe.throw(
			_("Company Email is mandatory: it is used to create the employee's login."),
			frappe.MandatoryError,
			title=_("Email Required"),
		)

	if doc.user_id or doc.flags.skip_auto_user:
		return

	if frappe.db.exists("User", email):
		linked = frappe.db.get_value("Employee", {"user_id": email}, "name")
		if linked:
			frappe.throw(
				_("A user with email {0} already exists and is linked to Employee {1}.").format(
					frappe.bold(email), frappe.bold(linked)
				),
				title=_("Duplicate Email"),
			)
		doc.user_id = email
		return

	doc.user_id = _create_user(doc, email)


def _login_email(doc):
	email = (doc.prefered_email or doc.company_email or doc.personal_email or "").strip().lower()
	return validate_email_address(email, throw=True) if email else ""


def _create_user(doc, email):
	parts = (doc.employee_name or doc.first_name or "").split()
	first_name = parts[0] if parts else email.split("@")[0]
	middle_name = parts[1] if len(parts) >= 3 else ""
	last_name = " ".join(parts[2:]) if len(parts) >= 3 else (parts[1] if len(parts) == 2 else "")

	user = frappe.new_doc("User")
	user.update(
		{
			"email": email,
			"enabled": 1,
			"first_name": first_name,
			"middle_name": middle_name,
			"last_name": last_name,
			"gender": doc.gender,
			"birth_date": doc.date_of_birth,
			"phone": doc.cell_number,
		}
	)
	user.append("roles", {"role": "Employee"})
	user.flags.no_welcome_mail = True  # employee_welcome.py sends BB Academy's own
	user.insert(ignore_permissions=True)
	return user.name
