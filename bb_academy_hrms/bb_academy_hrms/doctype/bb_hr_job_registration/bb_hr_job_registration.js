// Job Registration: the form-fee bill. Submit → Job Applicant created from the enquiry, application form emailed.
async function bb_hr_fill_candidate(frm, doctype, name) {
	if (!name) return;
	const r = await frappe.db.get_value(doctype, name, ["applicant_name", "phone_number", "email_id"]);
	await frm.set_value(r.message || {});
}

// "Has the money been collected?", with who and how much.
function bb_hr_fee_question(doc) {
	const rows = [
		[__("Applicant Name"), doc.applicant_name],
		[__("Mobile No"), doc.phone_number],
		[__("Amount"), format_currency(doc.amount)],
		[__("Payment Mode"), __(doc.payment_mode)],
		[__("Transaction / Reference No"), doc.payment_mode === "Cash" ? "" : doc.reference_no],
	]
		.filter(([, value]) => value)
		.map(
			([label, value]) =>
				`<tr><td class="text-muted" style="width:45%">${label}</td><td><b>${frappe.utils.escape_html(String(value))}</b></td></tr>`,
		)
		.join("");
	return `${__("Have you collected the registration fee from this applicant?")}
		<table class="table table-bordered mt-3 mb-3">${rows}</table>
		<span class="text-muted">${__("The application form will then be emailed to {0}.", [frappe.utils.escape_html(doc.email_id || "")])}</span>`;
}

// Submit asks that instead of Frappe's "Permanently Submit?", so there is still only one pop-up.
function bb_hr_confirm_fee_on_submit(frm) {
	const savesubmit = frm.savesubmit.bind(frm);
	frm.savesubmit = (...args) => {
		const confirm = frappe.confirm;
		frappe.confirm = (_message, yes, no) =>
			confirm(bb_hr_fee_question(frm.doc), yes, no, __("Yes, Money Collected"), __("Not Yet"));
		try {
			return savesubmit(...args); // calls frappe.confirm before it returns
		} finally {
			frappe.confirm = confirm;
		}
	};
}

frappe.ui.form.on("BB HR Job Registration", {
	setup(frm) {
		bb_hr_confirm_fee_on_submit(frm);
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
		// Without the "Asia/Kolkata" Frappe adds under a date and time.
		frm.get_docfield("form_sent_on").hide_timezone = 1;
		frm.set_df_property(
			"form_sent_on",
			"description",
			__("When the candidate was last emailed the link to the job application form."),
		);
		if (frm.doc.docstatus === 0 && !frm.is_new()) {
			frm.dashboard.clear_headline(); // ours says more than Frappe's "Submit this document to confirm"
			frm.set_intro(
				__("Submitting collects the fee, creates the Job Applicant and emails the pre-filled application form to {0}.", [
					frm.doc.email_id || __("the candidate"),
				]),
				"blue",
			);
		}
		if (frm.doc.docstatus === 1) {
			if (frm.doc.form_sent_on) {
				frm.set_intro(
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
