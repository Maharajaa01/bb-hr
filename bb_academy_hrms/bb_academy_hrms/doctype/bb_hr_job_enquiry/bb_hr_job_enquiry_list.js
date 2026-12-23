frappe.listview_settings["BB HR Job Enquiry"] = {
	get_indicator(doc) {
		const colour = { New: "orange", Registered: "green", Closed: "gray" }[doc.status] || "gray";
		return [__(doc.status), colour, `status,=,${doc.status}`];
	},
};
