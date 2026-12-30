// Send Job Enquiry: used by the Job Enquiry list and the Recruitment workspace.
// Asks for the candidate's email and sends them the link to the public enquiry form.
window.bb_hr_send_job_enquiry = function () {
	const dialog = new frappe.ui.Dialog({
		title: __("Send Job Enquiry"),
		fields: [
			{
				fieldname: "email",
				fieldtype: "Data",
				options: "Email",
				label: __("Applicant Email"),
				reqd: 1,
				description: __("The link to the Job Enquiry form will be sent to this email."),
			},
			{ fieldname: "applicant_name", fieldtype: "Data", label: __("Applicant Name (optional)") },
		],
		primary_action_label: __("Send"),
		primary_action(values) {
			frappe.call({
				method: "bb_academy_hrms.api.enquiry_invite.send_enquiry_link",
				args: values,
				btn: dialog.get_primary_btn(),
				freeze: true,
				callback(r) {
					if (r.exc) return;
					dialog.hide();
					frappe.show_alert({
						message: __("Job Enquiry link sent to {0}", [frappe.utils.escape_html(r.message)]),
						indicator: "green",
					});
				},
			});
		},
	});
	dialog.show();
};
