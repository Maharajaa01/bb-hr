# Copyright (c) 2026, Maha Raja and contributors
# For license information, please see license.txt

from frappe.model.document import Document


class BBHRPermissionRequest(Document):
	"""Leave / Late Arrival / Early Exit / In Between permission.

	The rules live in bb_academy_hrms.api.permissions so the PWA and Desk behave the same:
	validate checks the dates and times against the employee's shift, and a change of
	status (approve, reject, cancel) creates or cancels the unpaid Leave Application.
	"""

	def validate(self):
		from bb_academy_hrms.api.permissions import validate_request

		validate_request(self)

	def on_update(self):
		from bb_academy_hrms.api.permissions import after_status_change

		after_status_change(self)

	def on_trash(self):
		from bb_academy_hrms.api.permissions import before_delete

		before_delete(self)
