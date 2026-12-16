// Employee form: after a new employee is saved, ask HR which shift timing(s) they will work.
// Timings are grouped Morning / Afternoon / Evening; several can be picked if they don't overlap
// (a morning class and an evening class, say). Also available later from "Actions > Assign Shift".

frappe.ui.form.on("Employee", {
	before_save(frm) {
		frm.__bb_was_new = frm.is_new();
	},

	after_save(frm) {
		if (frm.__bb_was_new) {
			frm.__bb_was_new = false;
			if (!frappe.user.has_role(["HR Manager", "HR User", "System Manager"])) return;
			bb_hr_shift_dialog(frm, true);
		}
	},

	refresh(frm) {
		if (frm.is_new() || frm.doc.status !== "Active") return;
		if (!frappe.user.has_role(["HR Manager", "HR User", "System Manager"])) return;
		frm.add_custom_button(__("Assign Shift"), () => bb_hr_shift_dialog(frm, false), __("Actions"));
	},
});

const BB_HR_GROUPS = [
	{ key: "morning", label: __("Morning Shift"), hint: __("starts 4 AM - 11 AM"), colour: "#b45309", bg: "#fffbeb" },
	{ key: "afternoon", label: __("Afternoon Shift"), hint: __("starts 11 AM - 3 PM"), colour: "#0369a1", bg: "#f0f9ff" },
	{ key: "evening", label: __("Evening Shift"), hint: __("starts 3 PM onwards"), colour: "#a21caf", bg: "#fdf4ff" },
	{ key: "split", label: __("Split Shift (more than one session a day)"), hint: "", colour: "#4b5563", bg: "#f9fafb" },
];

function bb_hr_shift_dialog(frm, on_create) {
	frappe.call({
		method: "bb_academy_hrms.api.shifts.get_joining_shift_options",
		type: "GET",
		callback: (r) => bb_hr_render_shift_dialog(frm, r.message || {}, on_create),
	});
}

function bb_hr_render_shift_dialog(frm, groups, on_create) {
	const d = new frappe.ui.Dialog({
		title: on_create ? __("Select Shift for {0}", [frm.doc.employee_name]) : __("Assign Shift"),
		size: "large",
		fields: [
			{
				fieldtype: "HTML",
				fieldname: "intro",
				options: `<p class="text-muted">${__(
					"Choose the timing(s) {0} will work. You can tick more than one, e.g. a morning and an evening shift, as long as they don't overlap.",
					[frappe.utils.escape_html(frm.doc.employee_name || "")]
				)}</p>`,
			},
			{
				fieldtype: "Date",
				fieldname: "from_date",
				label: __("Shift Starts From"),
				reqd: 1,
				default:
					frm.doc.date_of_joining && frm.doc.date_of_joining > frappe.datetime.get_today()
						? frm.doc.date_of_joining
						: frappe.datetime.get_today(),
			},
			{ fieldtype: "HTML", fieldname: "groups" },
			{ fieldtype: "Section Break", label: __("Other Timing"), collapsible: 1 },
			{
				fieldtype: "HTML",
				fieldname: "other_hint",
				options: `<p class="text-muted small">${__("Not in the list? Enter the timing here and it will be created.")}</p>`,
			},
			{ fieldtype: "Time", fieldname: "start_time", label: __("Start Time") },
			{ fieldtype: "Column Break" },
			{ fieldtype: "Time", fieldname: "end_time", label: __("End Time") },
		],
		primary_action_label: __("Assign Shift"),
		primary_action(values) {
			const shift_types = [...d.$wrapper.find("input.bb-shift:checked")].map((el) => el.value);
			if (!shift_types.length && !values.start_time && !values.end_time) {
				frappe.msgprint({ title: __("No Shift Selected"), message: __("Pick at least one shift timing."), indicator: "orange" });
				return;
			}
			frappe.call({
				method: "bb_academy_hrms.api.shifts.assign_joining_shifts",
				args: {
					employee: frm.doc.name,
					from_date: values.from_date,
					shift_types,
					start_time: values.start_time || null,
					end_time: values.end_time || null,
				},
				freeze: true,
				freeze_message: __("Assigning shift..."),
				callback(r) {
					if (!r.message || !r.message.ok) return;
					d.hide();
					frappe.show_alert({
						message: __("Shift assigned: {0}", [r.message.shift_types.join(", ")]),
						indicator: "green",
					});
					frm.reload_doc();
				},
			});
		},
		secondary_action_label: on_create ? __("Skip for Now") : __("Cancel"),
		secondary_action() {
			d.hide();
			if (on_create) {
				frappe.show_alert({
					message: __("No shift assigned. Use Actions > Assign Shift to add one later."),
					indicator: "orange",
				});
			}
		},
	});

	d.fields_dict.groups.$wrapper.html(bb_hr_groups_html(groups));
	// highlight a card when its box is ticked
	d.$wrapper.on("change", "input.bb-shift", (e) => {
		$(e.target).closest("label").css("border-color", e.target.checked ? "var(--primary)" : "var(--border-color)");
	});
	d.show();
}

function bb_hr_groups_html(groups) {
	const esc = frappe.utils.escape_html;
	const sections = BB_HR_GROUPS.filter((g) => (groups[g.key] || []).length).map((g) => {
		const cards = groups[g.key]
			.map(
				(t) => `
			<label style="display:flex;align-items:center;gap:8px;margin:0;padding:8px 10px;border:1px solid var(--border-color);border-radius:8px;cursor:pointer;background:#fff">
				<input type="checkbox" class="bb-shift" value="${esc(t.name)}" style="margin:0">
				<span>
					<span style="font-weight:600">${esc(t.label)}</span><br>
					<span class="text-muted small">${t.employees ? __("{0} employee(s) on it", [t.employees]) : __("nobody on it yet")}</span>
				</span>
			</label>`
			)
			.join("");
		return `
		<div style="margin-bottom:14px;padding:10px 12px;border-radius:10px;background:${g.bg}">
			<div style="font-weight:600;color:${g.colour};margin-bottom:8px">
				${g.label} ${g.hint ? `<span class="text-muted small" style="font-weight:400">(${g.hint})</span>` : ""}
			</div>
			<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:8px">${cards}</div>
		</div>`;
	});
	return sections.length
		? `<div style="max-height:50vh;overflow-y:auto">${sections.join("")}</div>`
		: `<p class="text-muted">${__("No shift timings yet. Enter one under Other Timing below.")}</p>`;
}
