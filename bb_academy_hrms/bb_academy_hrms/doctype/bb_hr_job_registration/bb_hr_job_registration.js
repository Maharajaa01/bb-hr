// Job Registration: the form-fee bill. Submit → Job Applicant created from the enquiry, application form emailed.
async function bb_hr_fill_candidate(frm, doctype, name) {
	if (!name) return;
	const r = await frappe.db.get_value(doctype, name, ["applicant_name", "phone_number", "email_id"]);
	await frm.set_value(r.message || {});
}

frappe.ui.form.on("BB HR Job Registration", {
	setup(frm) {
		frm.set_query("job_applicant", () => ({
			filters: { bbhr_stage: ["in", ["Applied", "Registered"]], status: ["!=", "Rejected"], bbhr_registration: ["is", "not set"] },
		}));
		frm.set_query("job_enquiry", () => ({ filters: { status: "New" } }));
	},
	async onload(frm) {
		if (frm.is_new() && !frm.doc.amount) {
			const fee = await frappe.db.get_single_value("BB HR Settings", "application_fee");
			frm.set_value("amount", fee || 0);
		}
	},
	job_enquiry(frm) {
		return bb_hr_fill_candidate(frm, "BB HR Job Enquiry", frm.doc.job_enquiry);
	},
	job_applicant(frm) {
		if (!frm.doc.job_enquiry) return bb_hr_fill_candidate(frm, "Job Applicant", frm.doc.job_applicant);
	},
	refresh(frm) {
		if (frm.doc.docstatus === 0 && !frm.is_new()) {
			frm.dashboard.set_headline_alert(
				__("Submitting collects the fee, creates the Job Applicant and emails the pre-filled application form to {0}.", [
					frm.doc.email_id || __("the candidate"),
				]),
				"blue",
			);
		}
		if (frm.doc.docstatus === 1) {
			if (frm.doc.form_sent_on) {
				frm.dashboard.set_headline_alert(
					__("Application form emailed on {0}.", [frappe.datetime.str_to_user(frm.doc.form_sent_on)]),
					"green",
				);
			}
			frm.add_custom_button(__("Resend Application Form"), () =>
				frm.call("resend_application_form").then((r) => {
					frappe.show_alert({ message: __("Sent to {0}", [r.message]), indicator: "green" });
					frm.reload_doc();
				}),
			);
		}
		if (frm.doc.job_enquiry) {
			frm.add_custom_button(__("Job Enquiry"), () => frappe.set_route("Form", "BB HR Job Enquiry", frm.doc.job_enquiry), __("View"));
		}
		if (frm.doc.job_applicant) {
			frm.add_custom_button(__("Job Applicant"), () => frappe.set_route("Form", "Job Applicant", frm.doc.job_applicant), __("View"));
		}
	},
});
