// Hiring flow buttons HRMS leaves out: Job Offer → Appointment Letter and Employee Onboarding.
frappe.ui.form.on("Job Offer", {
	refresh(frm) {
		if (frm.doc.docstatus !== 1 || frm.doc.status !== "Accepted") return;

		frappe.db
			.get_value("Job Applicant", frm.doc.job_applicant, "bbhr_joining_date")
			.then(({ message }) => {
				const joining = (message && message.bbhr_joining_date) || frappe.datetime.get_today();

				frm.add_custom_button(
					__("Appointment Letter"),
					() => {
						frappe.route_options = {
							job_applicant: frm.doc.job_applicant,
							company: frm.doc.company,
							appointment_date: joining,
						};
						frappe.new_doc("Appointment Letter");
					},
					__("Create"),
				);

				frm.add_custom_button(
					__("Employee Onboarding"),
					() => {
						frappe.route_options = {
							job_applicant: frm.doc.job_applicant,
							job_offer: frm.doc.name,
							company: frm.doc.company,
							designation: frm.doc.designation,
							date_of_joining: joining,
							boarding_begins_on: joining,
						};
						frappe.new_doc("Employee Onboarding");
					},
					__("Create"),
				);
			});
	},
});
