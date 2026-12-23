// Job Enquiry: HR reviews it, then registers the candidate (which creates the Job Applicant).
frappe.ui.form.on("BB HR Job Enquiry", {
	async refresh(frm) {
		if (frm.is_new()) return;
		if (frm.doc.status === "New") {
			frm.dashboard.set_headline_alert(
				__("Register the candidate (collect the form fee): the Job Applicant is created and the application form is emailed."),
				"orange",
			);
			frm.add_custom_button(__("Register & Collect Fee"), () =>
				frappe.new_doc("BB HR Job Registration", { job_enquiry: frm.doc.name }),
			);
			frm.change_custom_button_type(__("Register & Collect Fee"), null, "primary");
			return;
		}
		if (frm.doc.status === "Registered") {
			const name = frm.doc.name;
			const r = await frappe.db.get_value("Job Applicant", { bbhr_job_enquiry: name }, "name");
			const applicant = r.message && r.message.name;
			if (!applicant || frm.doc.name !== name) return;
			frm.remove_custom_button(__("Open Job Applicant"));
			frm.add_custom_button(__("Open Job Applicant"), () => frappe.set_route("Form", "Job Applicant", applicant));
		}
	},
});
