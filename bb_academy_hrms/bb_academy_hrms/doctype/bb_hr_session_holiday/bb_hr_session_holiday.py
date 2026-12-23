# Copyright (c) 2026, Maha Raja and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class BBHRSessionHoliday(Document):
	"""One session of a day is a holiday (paid, not missed); the rest of the day is worked.

	The rules live in bb_academy_hrms.utils.session_holiday (lookups) and utils.penalties (pay).
	"""

	def validate(self):
		dup = frappe.db.exists(
			"BB HR Session Holiday",
			{
				"date": self.date,
				"session": self.session,
				"employment_type": self.employment_type or ["is", "not set"],
				"name": ["!=", self.name or ""],
			},
		)
		if dup:
			frappe.throw(_("{0} session on {1} is already a holiday ({2}).").format(self.session, frappe.format(self.date, "Date"), dup))
