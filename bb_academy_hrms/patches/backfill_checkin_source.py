from bb_academy_hrms.setup.install import CHECKIN_FIELDS
from bb_academy_hrms.utils.checkin_source import backfill


def execute():
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

	create_custom_fields(CHECKIN_FIELDS, update=True)
	backfill()
