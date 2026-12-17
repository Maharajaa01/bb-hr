# Copyright (c) 2026, Maha Raja and contributors
# For license information, please see license.txt

from frappe.model.document import Document


class BBHRNoClass(Document):
	"""HR told the teacher there is no class in this session: unpaid, but no penalty.

	The rules live in bb_academy_hrms.utils.no_class (lookups) and utils.penalties (pay).
	"""

	def validate(self):
		from bb_academy_hrms.utils.no_class import validate_entry

		validate_entry(self)
