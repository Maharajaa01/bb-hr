frappe.listview_settings["BB HR Job Enquiry"] = {
	get_indicator(doc) {
		const colour = { New: "orange", Registered: "green", Closed: "gray" }[doc.status] || "gray";
		return [__(doc.status), colour, `status,=,${doc.status}`];
	},
	onload(listview) {
		if (!frappe.model.can_create("BB HR Job Enquiry")) return;
		listview.page.add_inner_button(__("Send Job Enquiry"), async () => {
			await frappe.require("/assets/bb_academy_hrms/js/send_job_enquiry.js");
			window.bb_hr_send_job_enquiry();
		});
	},
};
