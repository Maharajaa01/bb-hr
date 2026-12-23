frappe.listview_settings["BB HR Job Registration"] = {
	get_indicator(doc) {
		if (doc.docstatus === 2) return [__("Cancelled"), "red", "docstatus,=,2"];
		if (doc.docstatus === 0) return [__("Draft"), "orange", "docstatus,=,0"];
		return [__("Paid"), "green", "docstatus,=,1"];
	},
};
