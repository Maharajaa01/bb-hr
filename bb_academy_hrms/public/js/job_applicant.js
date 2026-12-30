// Job Applicant: show where the candidate is in BB Academy's recruitment and what HR does next.
const BB_HR_NEXT_STEP = {
	Applied: __("Register the candidate (collect the form fee): the application form is then emailed, pre-filled."),
	Registered: __("Fee collected and application form emailed. Hold the communication test (Interview tab)."),
	"Communication Test": __("Enter the communication test result in the Interview tab."),
	"MD Review": __("Overqualified: send the candidate to the MD and record the MD's decision."),
	"Demo Class": __("Give a topic and date for the demo class; Manager, Senior and HR rate it."),
	Offer: __("Fill Terms Offered in the Office Use tab, then create the Job Offer."),
	Appointed: __("Joined as an employee. The joining kit is on the Employee record."),
	Rejected: __("Not taken forward."),
};
const BB_HR_STAGE_COLOUR = {
	Applied: "orange",
	Registered: "cyan",
	"Communication Test": "yellow",
	"MD Review": "purple",
	"Demo Class": "blue",
	Offer: "green",
	Appointed: "green",
	Rejected: "red",
};

frappe.ui.form.on("Job Applicant", {
	refresh(frm) {
		const stage = frm.doc.bbhr_stage || "Applied";
		if (!frm.is_new()) {
			const fee_due =
				!frm.doc.bbhr_registration &&
				!frm.doc.bbhr_fee_paid &&
				["Applied", "Registered"].includes(stage) &&
				frm.doc.status !== "Rejected";
			const on = (fieldname) => [frappe.datetime.str_to_user(frm.doc[fieldname])];
			const form_line = frm.doc.bbhr_form_submitted_on
				? __("Application form submitted by the candidate on {0}.", on("bbhr_form_submitted_on"))
				: frm.doc.bbhr_form_sent_on
					? __("Application form emailed on {0}; not yet submitted.", on("bbhr_form_sent_on"))
					: "";
			frm.set_intro(
				`<b>${__(stage)}</b>: ${BB_HR_NEXT_STEP[stage] || ""}` +
					(fee_due ? `<br>${__("Registration fee not yet collected.")}` : "") +
					(form_line ? `<br>${form_line}` : ""),
				BB_HR_STAGE_COLOUR[stage] || "gray",
			);
		}
		if (frm.is_new()) return;
		if (!frm.doc.bbhr_registration && ["Applied", "Registered"].includes(stage) && frm.doc.status !== "Rejected") {
			frm.add_custom_button(__("Register & Collect Fee"), () =>
				frappe.new_doc("BB HR Job Registration", { job_applicant: frm.doc.name }),
			);
			frm.change_custom_button_type(__("Register & Collect Fee"), null, "primary");
		}
		if (frm.doc.bbhr_job_enquiry) {
			frm.add_custom_button(__("Job Enquiry"), () =>
				frappe.set_route("Form", "BB HR Job Enquiry", frm.doc.bbhr_job_enquiry), __("View"));
		}
		if (frm.doc.bbhr_registration) {
			frm.add_custom_button(__("Registration"), () =>
				frappe.set_route("Form", "BB HR Job Registration", frm.doc.bbhr_registration), __("View"));
		}
	},
});

// 10th / 12th Percentage follows Mark and Out Of Marks (the server recomputes it on save).
function bb_hr_school_percentage(frm, prefix) {
	const mark = String(frm.doc[`${prefix}_mark`] || "").trim();
	const outOf = cint(frm.doc[`${prefix}_out_of`]);
	const m = Number(mark);
	if (!mark || !outOf || Number.isNaN(m)) return;
	frm.set_value(`${prefix}_percentage`, m >= 0 && m <= outOf ? flt((m * 100) / outOf, 2) : null);
}

frappe.ui.form.on("Job Applicant", {
	bbhr_sslc_mark: (frm) => bb_hr_school_percentage(frm, "bbhr_sslc"),
	bbhr_sslc_out_of: (frm) => bb_hr_school_percentage(frm, "bbhr_sslc"),
	bbhr_hsc_mark: (frm) => bb_hr_school_percentage(frm, "bbhr_hsc"),
	bbhr_hsc_out_of: (frm) => bb_hr_school_percentage(frm, "bbhr_hsc"),
});
