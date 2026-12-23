"""Load BB Academy's joining kit list into BB HR Settings once; HR sets the prices there."""

import frappe

KIT = {
	"Internship": [("Uniform Coat", True), ("Red & Blue Pen", False), ("Referral Coupon", False)],
	"Permanent": [("Uniform Saree Material", False), ("Uniform Pant Material", False), ("Uniform Coat", True)],
}


def execute():
	frappe.reload_doc("bb_academy_hrms", "doctype", "bb_hr_kit_setting")
	frappe.reload_doc("bb_academy_hrms", "doctype", "bb_hr_settings")
	settings = frappe.get_single("BB HR Settings")
	if settings.get("kit_items"):
		return
	for joining_type, items in KIT.items():
		for item, has_size in items:
			settings.append(
				"kit_items",
				{"joining_type": joining_type, "item": item, "amount": 0, "default_qty": 1, "has_size": int(has_size)},
			)
	if not settings.application_fee:
		settings.application_fee = 300
	settings.flags.ignore_validate = True
	settings.save(ignore_permissions=True)
