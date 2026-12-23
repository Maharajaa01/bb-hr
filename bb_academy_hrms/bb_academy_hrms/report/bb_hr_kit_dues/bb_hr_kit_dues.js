frappe.query_reports["BB HR Kit Dues"] = {
	filters: [
		{ fieldname: "employee", label: __("Employee"), fieldtype: "Link", options: "Employee" },
		{ fieldname: "joining_type", label: __("Joining Type"), fieldtype: "Select", options: "\nInternship\nPermanent" },
		{
			fieldname: "show",
			label: __("Show"),
			fieldtype: "Select",
			options: "Pending\nNot Given\nNot Paid\nAll",
			default: "Pending",
		},
	],
};
