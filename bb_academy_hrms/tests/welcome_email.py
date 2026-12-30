"""Welcome email on Employee creation, against the real site - nothing is committed or sent.

    bench --site <site> execute bb_academy_hrms.tests.welcome_email.run

One transaction, rolled back at the end; frappe.db.commit and EmailQueue.send are patched to
raise. The mails are only read back from the Email Queue rows inside the transaction.
"""

import email
import re
from email.policy import default
from unittest.mock import patch

import frappe
from frappe.utils import get_url
from frappe.utils.password import update_password

from bb_academy_hrms.tests.integration import check


def _forbidden(*a, **kw):
	raise RuntimeError("commit or send attempted during BB HR welcome email test")


def _load_hooks_from_disk():
	"""Test the hooks.py on disk without touching the site's shared hooks cache."""
	fresh = frappe._load_app_hooks()
	frappe.local.doc_events_hooks = None
	with patch("frappe.get_hooks", lambda hook=None, default=None, app_name=None: fresh.get(hook, default)):
		frappe.get_doc_hooks()


def _employee(address, **values):
	doc = frappe.new_doc("Employee")
	doc.update(
		{
			"first_name": "Welcome",
			"last_name": "<b>Test</b>",
			"gender": frappe.db.get_value("Gender", {}, "name"),
			"date_of_birth": "1995-01-01",
			"date_of_joining": "2026-01-01",
			"company": frappe.db.get_value("Company", {}, "name"),
			"status": "Active",
			"company_email": address,
			"prefered_contact_email": "Company Email",
			**values,
		}
	)
	return doc.insert(ignore_permissions=True)


def _mails(address):
	"""HTML bodies queued for an address."""
	queues = frappe.get_all("Email Queue Recipient", {"recipient": address}, pluck="parent")
	bodies = []
	for name in queues:
		msg = email.message_from_string(frappe.db.get_value("Email Queue", name, "message"), policy=default)
		bodies.append(msg.get_body(("html",)).get_content())
	return bodies


def t_new_login():
	address = "bbhr.welcome1@example.com"
	emp = _employee(address)
	check(emp.user_id == address, "login not created")
	mails = _mails(address)
	check(len(mails) == 1, f"expected exactly one mail, got {len(mails)}")
	body = mails[0]
	check(address in body, "user name missing")
	for route in ("/bbhr", "/performance", "/bbhelp"):
		check(f'href="{get_url(route)}"' in body, f"{route} link missing")
	check("<b>Test</b>" not in body, "employee name not escaped")

	key = re.search(r"/update-password\?key=(\w+)", body)
	check(key, "set-password link missing")
	stored = frappe.db.get_value("User", address, "reset_password_key")
	check(stored == frappe.utils.data.sha256_hash(key.group(1)), "emailed link does not match the user's key")


def t_existing_login_keeps_password():
	address = "bbhr.welcome2@example.com"
	user = frappe.new_doc("User").update({"email": address, "first_name": "Old"})
	user.flags.no_welcome_mail = True
	user.insert(ignore_permissions=True)
	update_password(address, "Bbhr-test-only-91!")
	_employee(address)
	mails = _mails(address)
	check(len(mails) == 1, f"expected exactly one mail, got {len(mails)}")
	check("update-password" not in mails[0], "existing user was sent a set-password link")
	check(not frappe.db.get_value("User", address, "reset_password_key"), "existing user's key was reset")


def t_inactive_gets_nothing():
	address = "bbhr.welcome3@example.com"
	_employee(address, status="Inactive")
	check(not _mails(address), "inactive employee was emailed")


def t_mail_failure_keeps_employee():
	address = "bbhr.welcome4@example.com"
	with patch("frappe.sendmail", side_effect=frappe.OutgoingEmailError("no account")):
		emp = _employee(address)
	check(frappe.db.exists("Employee", emp.name), "mail failure blocked the employee")
	check(frappe.db.exists("User", address), "mail failure removed the login")


TESTS = [t_new_login, t_existing_login_keeps_password, t_inactive_gets_nothing, t_mail_failure_keeps_employee]


def run():
	failed = 0
	with (
		patch.object(frappe.db, "commit", _forbidden),
		patch("frappe.email.doctype.email_queue.email_queue.EmailQueue.send", _forbidden),
		patch("hrms.telemetry._skip_context", return_value=True),
	):
		_load_hooks_from_disk()
		frappe.set_user("Administrator")
		try:
			for fn in TESTS:
				frappe.db.savepoint("bbhr_mail")
				try:
					fn()
					print("PASS ", fn.__name__)
				except Exception:
					failed += 1
					print("FAIL ", fn.__name__, "\n", frappe.get_traceback())
				frappe.db.rollback(save_point="bbhr_mail")
		finally:
			frappe.db.rollback()
	print(f"\n{len(TESTS) - failed} passed, {failed} failed (all changes rolled back)")
	if failed:
		raise SystemExit(1)
