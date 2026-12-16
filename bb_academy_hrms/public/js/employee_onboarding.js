// Last step of the hiring flow: once the Employee exists, put them on a Training Event.
frappe.ui.form.on("Employee Onboarding", {
	refresh(frm) {
		if (frm.doc.docstatus !== 1 || !frm.doc.employee) return;

		frm.add_custom_button(
			__("Training Event"),
			() => {
				frappe.model.with_doctype("Training Event", () => {
					const event = frappe.model.get_new_doc("Training Event");
					event.company = frm.doc.company;
					const row = frappe.model.add_child(event, "employees");
					row.employee = frm.doc.employee;
					row.employee_name = frm.doc.employee_name;
					row.department = frm.doc.department;
					frappe.set_route("Form", "Training Event", event.name);
				});
			},
			__("Create"),
		);
	},
});
