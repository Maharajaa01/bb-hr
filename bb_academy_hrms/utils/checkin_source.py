"""Where a check-in came from: the BB HR mobile app, a biometric machine, or HR by hand.

Each path sets `Employee Checkin.bbhr_source` itself (api/attendance.punch -> Mobile,
integrations/zkteco_push -> Biometric, api/checkin_report.create_manual_checkin -> Manual).
`before_insert` fills it for anything else from `device_id`, and the backfill patch uses the
same rule for older rows.
"""

import frappe

MOBILE = "Mobile"
BIOMETRIC = "Biometric"
MANUAL = "Manual"
SOURCES = (MOBILE, BIOMETRIC, MANUAL)

MANUAL_PREFIX = "BB HR · Manual"
MOBILE_PREFIXES = ("BB HR", "BB Academy app")


def source_of(device_id):
	d = (device_id or "").strip()
	if not d or d.startswith(MANUAL_PREFIX):
		# no device: typed into Desk by a person
		return MANUAL
	if d.startswith(MOBILE_PREFIXES):
		return MOBILE
	# anything else names a physical device (ZKTeco push, or another attendance-machine sync)
	return BIOMETRIC


def before_insert(doc, method=None):
	if doc.get("bbhr_source") not in SOURCES:
		doc.bbhr_source = source_of(doc.get("device_id"))


def backfill():
	rows = frappe.db.sql(
		"select name, device_id from `tabEmployee Checkin` where ifnull(bbhr_source, '') = ''", as_dict=True
	)
	by_source = {}
	for r in rows:
		by_source.setdefault(source_of(r.device_id), []).append(r.name)
	for source, names in by_source.items():
		for i in range(0, len(names), 1000):
			frappe.db.sql(
				"update `tabEmployee Checkin` set bbhr_source=%s where name in %s",
				(source, tuple(names[i : i + 1000])),
			)
	return {k: len(v) for k, v in by_source.items()}
