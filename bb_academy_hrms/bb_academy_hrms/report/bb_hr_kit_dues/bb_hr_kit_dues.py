"""Joining kit items still to be given, and amounts staff have still to pay."""

import frappe
from frappe import _


def execute(filters=None):
	filters = frappe._dict(filters or {})
	kit = frappe.qb.DocType("BB HR Kit Item")
	emp = frappe.qb.DocType("Employee")
	query = (
		frappe.qb.from_(kit)
		.join(emp)
		.on(kit.parent == emp.name)
		.select(
			emp.name.as_("employee"),
			emp.employee_name,
			emp.bbhr_joining_type.as_("joining_type"),
			emp.date_of_joining,
			kit.item,
			kit.qty,
			kit.size,
			kit.given,
			kit.given_date,
			kit.amount,
			kit.amount_paid,
			kit.paid_date,
			kit.balance,
		)
		.where((kit.parenttype == "Employee") & (kit.parentfield == "bbhr_kit_items"))
		.orderby(emp.employee_name)
		.orderby(kit.idx)
	)
	if filters.employee:
		query = query.where(emp.name == filters.employee)
	if filters.joining_type:
		query = query.where(emp.bbhr_joining_type == filters.joining_type)
	show = filters.show or "Pending"
	if show == "Pending":
		query = query.where((kit.given == 0) | (kit.balance > 0))
	elif show == "Not Given":
		query = query.where(kit.given == 0)
	elif show == "Not Paid":
		query = query.where(kit.balance > 0)

	columns = [
		{"fieldname": "employee", "label": _("Employee"), "fieldtype": "Link", "options": "Employee", "width": 120},
		{"fieldname": "employee_name", "label": _("Name"), "fieldtype": "Data", "width": 160},
		{"fieldname": "joining_type", "label": _("Joining Type"), "fieldtype": "Data", "width": 100},
		{"fieldname": "date_of_joining", "label": _("Joined"), "fieldtype": "Date", "width": 100},
		{"fieldname": "item", "label": _("Item"), "fieldtype": "Data", "width": 170},
		{"fieldname": "qty", "label": _("Qty"), "fieldtype": "Int", "width": 60},
		{"fieldname": "size", "label": _("Size"), "fieldtype": "Data", "width": 70},
		{"fieldname": "given", "label": _("Given"), "fieldtype": "Check", "width": 70},
		{"fieldname": "given_date", "label": _("Given On"), "fieldtype": "Date", "width": 100},
		{"fieldname": "amount", "label": _("Amount"), "fieldtype": "Currency", "width": 100},
		{"fieldname": "amount_paid", "label": _("Paid"), "fieldtype": "Currency", "width": 100},
		{"fieldname": "paid_date", "label": _("Paid On"), "fieldtype": "Date", "width": 100},
		{"fieldname": "balance", "label": _("Balance"), "fieldtype": "Currency", "width": 100},
	]
	return columns, query.run(as_dict=True)
