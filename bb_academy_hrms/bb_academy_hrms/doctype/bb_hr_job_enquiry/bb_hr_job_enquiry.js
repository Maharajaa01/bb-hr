// Job Enquiry: HR reviews it, then registers the candidate (which creates the Job Applicant).
// Items given at the enquiry: [picture background (r, g, b), picture (inside a 48 × 48 svg)].
const GIVEN_ART = {
	given_brochure: [
		"37, 99, 235",
		`<path d="M5 10l13-4v32L5 42z" fill="#3b82f6"/><path d="M18 6l12 4v32l-12-4z" fill="#93c5fd"/><path d="M30 10l13-4v32l-13 4z" fill="#2563eb"/><circle cx="24" cy="17" r="4" fill="#fbbf24"/><path d="M20.5 25l7 2.300M20.5 30l7 2.300M8.5 18l6-1.800M8.5 23l6-1.800M33.5 18l6-1.800M33.5 23l6-1.8" stroke="#fff" stroke-width="2" stroke-linecap="round"/>`,
	],
	given_calendar: [
		"220, 38, 38",
		`<rect x="6" y="9" width="36" height="33" rx="4" fill="#fff" stroke="#fca5a5" stroke-width="1.5"/><path d="M6 19v-6a4 4 0 0 1 4-4h28a4 4 0 0 1 4 4v6z" fill="#ef4444"/><path d="M15 5v8M33 5v8" stroke="#7f1d1d" stroke-width="3" stroke-linecap="round"/><g fill="#cbd5e1"><rect x="11" y="23" width="6" height="5" rx="1"/><rect x="21" y="23" width="6" height="5" rx="1"/><rect x="31" y="23" width="6" height="5" rx="1"/><rect x="11" y="32" width="6" height="5" rx="1"/><rect x="31" y="32" width="6" height="5" rx="1"/></g><rect x="20" y="31" width="8" height="7" rx="1.5" fill="#f59e0b"/>`,
	],
	given_visiting_card: [
		"13, 148, 136",
		`<rect x="9" y="8" width="35" height="23" rx="3" fill="#5eead4"/><rect x="4" y="15" width="37" height="25" rx="3" fill="#0f766e"/><circle cx="13.5" cy="24" r="4" fill="#fde68a"/><path d="M7 35a6.5 6.5 0 0 1 13 0z" fill="#fde68a"/><path d="M25 23h11M25 28.500h11M25 34h7" stroke="#fff" stroke-width="2" stroke-linecap="round"/>`,
	],
	given_pen: [
		"124, 58, 237",
		`<path d="M6 42l3-11 8 8z" fill="#fcd9b6"/><path d="M6 42l1.2-4.4 3.2 3.200z" fill="#1e293b"/><path d="M9 31L30 10l8 8-21 21z" fill="#8b5cf6"/><path d="M13 35L34 14l4 4-21 21z" fill="#6d28d9"/><path d="M30 10l3-3a4 4 0 0 1 5.6 0L41 9.400a4 4 0 0 1 0 5.600l-3 3z" fill="#fbbf24"/><path d="M24 42h18" stroke="#a78bfa" stroke-width="2.5" stroke-linecap="round"/>`,
	],
	given_job_poster: [
		"234, 88, 12",
		`<rect x="8" y="4" width="32" height="40" rx="3" fill="#fb923c"/><rect x="11" y="7" width="26" height="8" rx="1.5" fill="#fff"/><path d="M15 11h18" stroke="#ea580c" stroke-width="2.5" stroke-linecap="round"/><path d="M20 22v-2a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" fill="none" stroke="#7c2d12" stroke-width="2"/><rect x="14" y="22" width="20" height="13" rx="2" fill="#9a3412"/><path d="M14 28h20" stroke="#fdba74" stroke-width="1.5"/><rect x="22" y="26.5" width="4" height="4" rx="1" fill="#fde68a"/><path d="M15 39.500h18" stroke="#fff" stroke-width="2" stroke-linecap="round"/>`,
	],
	given_admission_poster: [
		"22, 163, 74",
		`<rect x="8" y="4" width="32" height="40" rx="3" fill="#4ade80"/><path d="M24 9l14 6-14 6-14-6z" fill="#14532d"/><path d="M16 18.500v5c0 2 3.6 3.5 8 3.500s8-1.5 8-3.500v-5l-8 3.500z" fill="#166534"/><path d="M36 16v7" stroke="#fbbf24" stroke-width="2" stroke-linecap="round"/><circle cx="36" cy="24.5" r="1.8" fill="#fbbf24"/><rect x="12" y="31" width="24" height="8" rx="2" fill="#fff"/><path d="M16 35h16" stroke="#16a34a" stroke-width="2.5" stroke-linecap="round"/>`,
	],
};
const GIVEN_ITEMS = Object.keys(GIVEN_ART);

const GIVEN_STYLE = `<style>
	.bb-given { max-width: 680px; border: 1px solid var(--border-color, #e2e8f0); border-radius: 14px; overflow: hidden; background: var(--card-bg, #ffffff); box-shadow: 0 1px 3px rgba(15, 23, 42, .08); }
	.bb-given table { width: 100%; margin: 0; border-collapse: collapse; }
	.bb-given th { padding: 12px 16px; background: var(--subtle-fg, #f8fafc); color: var(--text-muted, #64748b); font-size: 12px; font-weight: 600; text-align: left; border-bottom: 1px solid var(--border-color, #e2e8f0); }
	.bb-given td { padding: 10px 16px; vertical-align: middle; border-bottom: 1px solid var(--border-color, #e2e8f0); }
	.bb-given tbody tr:hover td { background: var(--subtle-fg, #f8fafc); }
	.bb-given .bb-c-status { width: 130px; }
	.bb-given .bb-c-tick { width: 130px; text-align: right; }
	.bb-given label { position: relative; margin: 0; cursor: pointer; }
	.bb-given .bb-off label { cursor: default; }
	.bb-given .bb-item { display: block; font-size: 14px; font-weight: 600; color: var(--text-color, #1e293b); }
	.bb-given .bb-pic { display: inline-block; vertical-align: middle; margin-right: 14px; padding: 8px; border-radius: 12px; line-height: 0; }
	.bb-given .bb-pic svg { width: 36px; height: 36px; }
	.bb-given .bb-pill { display: inline-block; padding: 3px 11px; border-radius: 20px; font-size: 12px; font-weight: 600; white-space: nowrap; background: var(--control-bg, #f1f5f9); color: var(--text-muted, #64748b); }
	.bb-given tr.on .bb-pill { background: #dcfce7; color: #166534; }
	.bb-given input { position: absolute; opacity: 0; width: 1px !important; height: 1px !important; margin: 0; }
	.bb-given .bb-tick { display: inline-block; vertical-align: middle; box-sizing: border-box; width: 24px; height: 24px; border: 2px solid #94a3b8; border-radius: 7px; line-height: 0; }
	.bb-given .bb-tick svg { width: 20px; height: 20px; visibility: hidden; }
	.bb-given .on .bb-tick { background: #16a34a; border-color: #16a34a; }
	.bb-given .on .bb-tick svg { visibility: visible; }
	.bb-given input:focus-visible + .bb-tick { outline: 2px solid #2563eb; outline-offset: 2px; }
	.bb-given .bb-all { color: var(--text-color, #1e293b); font-size: 13px; white-space: nowrap; }
	.bb-given .bb-all .bb-tick { margin-left: 8px; }
	.bb-given .bb-foot { padding: 12px 16px; overflow: hidden; line-height: 28px; }
	.bb-given .bb-foot .btn { float: right; padding-left: 20px; padding-right: 20px; }
	.bb-given .bb-count { font-weight: 600; color: var(--text-muted, #64748b); }
</style>`;
const GIVEN_TICK = `<span class="bb-tick"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M5 10.5l3.5 3.5L15 7" fill="none" stroke="#fff" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg></span>`;

// "Given at Enquiry" as one table with Select All; the checkboxes behind it hold the values.
function render_given_table(frm) {
	const field = frm.fields_dict.given_table;
	if (!field) return;
	frm.toggle_display(GIVEN_ITEMS, false);
	const can_edit = frm.is_new() || Boolean(frm.perm[0] && frm.perm[0].write);
	const disabled = can_edit ? "" : "disabled";
	const rows = GIVEN_ITEMS.map((fieldname) => {
		const [tint, art] = GIVEN_ART[fieldname];
		const label = frappe.utils.escape_html(__(frm.get_docfield(fieldname).label));
		return `<tr>
			<td><label class="bb-item" for="bb-${fieldname}"><span class="bb-pic" style="background:rgba(${tint}, .13)"><svg viewBox="0 0 48 48" aria-hidden="true">${art}</svg></span>${label}</label></td>
			<td class="bb-c-status"><span class="bb-pill"></span></td>
			<td class="bb-c-tick"><label><input type="checkbox" id="bb-${fieldname}" data-item="${fieldname}" aria-label="${label}" ${disabled}>${GIVEN_TICK}</label></td>
		</tr>`;
	}).join("");
	const $table = $(`<div class="bb-given ${can_edit ? "" : "bb-off"}">
		${GIVEN_STYLE}
		<table>
			<thead><tr>
				<th>${__("Item")}</th>
				<th class="bb-c-status">${__("Status")}</th>
				<th class="bb-c-tick"><label class="bb-all">${__("Select All")}<input type="checkbox" data-all ${disabled}>${GIVEN_TICK}</label></th>
			</tr></thead>
			<tbody>${rows}</tbody>
		</table>
		<div class="bb-foot">
			${can_edit ? `<button type="button" class="btn btn-primary btn-sm">${__("Update")}</button>` : ""}
			<span class="bb-count"></span>
		</div>
	</div>`);
	field.$wrapper.empty().append($table);

	$table.on("change", "[data-item]", (e) => frm.set_value(e.target.dataset.item, e.target.checked ? 1 : 0));
	$table.on("change", "[data-all]", (e) => {
		const value = e.target.checked ? 1 : 0;
		frm.set_value(Object.fromEntries(GIVEN_ITEMS.map((f) => [f, value])));
	});
	$table.on("click", "button", () => frm.save());
	sync_given_table(frm);
}

function sync_given_table(frm) {
	const $wrapper = frm.fields_dict.given_table.$wrapper;
	const given = GIVEN_ITEMS.filter((f) => cint(frm.doc[f]));
	GIVEN_ITEMS.forEach((f) => {
		const on = given.includes(f);
		const $row = $wrapper.find(`[data-item=${f}]`).prop("checked", on).closest("tr");
		$row.toggleClass("on", on).find(".bb-pill").text(on ? __("Given") : __("Not given"));
	});
	const all = given.length === GIVEN_ITEMS.length;
	$wrapper.find("[data-all]").prop("checked", all).parent().toggleClass("on", all);
	$wrapper.find(".bb-count").text(__("{0} of {1} given", [given.length, GIVEN_ITEMS.length]));
}

frappe.ui.form.on("BB HR Job Enquiry", {
	...Object.fromEntries(GIVEN_ITEMS.map((f) => [f, sync_given_table])),
	async refresh(frm) {
		render_given_table(frm);
		if (frm.is_new()) return;
		if (frm.doc.status === "New") {
			frm.set_intro(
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
