// Shared helpers for the public recruitment pages (/job-enquiry, /job-application-form).
window.bbForms = (() => {
	const $ = (sel, root = document) => root.querySelector(sel);
	const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

	// Chip / tile groups behave as radios: role="radio" + aria-checked, keyboard friendly.
	// Chip groups. radioGroup: one choice (role="radio"); checkGroup: several (role="checkbox").
	// guard(), if given, can refuse a change by returning false.
	function chipGroup(group, multi, onChange, guard) {
		const role = multi ? "checkbox" : "radio";
		const items = $$(`[role=${role}]`, group);
		const value = () => {
			const on = items.filter((i) => i.getAttribute("aria-checked") === "true").map((i) => i.dataset.value);
			return multi ? on : on[0] || "";
		};
		const toggle = (item) => {
			if (guard && guard() === false) return;
			if (multi) {
				item.setAttribute("aria-checked", item.getAttribute("aria-checked") === "true" ? "false" : "true");
			} else {
				items.forEach((i) => i.setAttribute("aria-checked", i === item ? "true" : "false"));
			}
			group.classList.remove("bb-invalid");
			onChange && onChange(value(), item);
		};
		items.forEach((item) => {
			item.tabIndex = 0;
			item.setAttribute("aria-checked", "false");
			item.addEventListener("click", () => toggle(item));
			item.addEventListener("keydown", (e) => {
				if (e.key === " " || e.key === "Enter") { e.preventDefault(); toggle(item); }
			});
		});
		return { get: value, multi };
	}
	const radioGroup = (group, onChange, guard) => chipGroup(group, false, onChange, guard);
	const checkGroup = (group, onChange, guard) => chipGroup(group, true, onChange, guard);

	function textFromHtml(html) {
		const d = document.createElement("div");
		d.innerHTML = html;
		return d.textContent || "";
	}

	// The message to show from a failed Frappe call.
	function errorMessage(body, status) {
		if (status === 429) return "Too many attempts. Please try again after some time.";
		try {
			if (body && body._server_messages) {
				const msgs = JSON.parse(body._server_messages).map((m) => {
					try { return JSON.parse(m).message; } catch (e) { return m; }
				});
				return textFromHtml(msgs.join("\n"));
			}
			if (body && body.exception) return textFromHtml(String(body.exception).split(":").slice(1).join(":"));
		} catch (e) { /* fall through */ }
		return "Something went wrong. Please check your internet connection and try again.";
	}

	async function post(method, formData) {
		const res = await fetch(`/api/method/${method}`, {
			method: "POST",
			headers: { Accept: "application/json", "X-Frappe-CSRF-Token": window.csrf_token || "" },
			body: formData,
		});
		let body = null;
		try { body = await res.json(); } catch (e) { /* not JSON */ }
		if (!res.ok) throw new Error(errorMessage(body, res.status));
		return body && body.message;
	}

	function showError(box, msg) {
		box.textContent = msg;
		box.hidden = false;
		box.scrollIntoView({ behavior: "smooth", block: "center" });
	}

	function markInvalid(el) {
		el.classList.add("bb-invalid");
		const clear = () => el.classList.remove("bb-invalid");
		el.addEventListener("input", clear, { once: true });
		el.addEventListener("change", clear, { once: true });
	}

	function fileLabel(input, label) {
		input.addEventListener("change", () => {
			const f = input.files[0];
			label.textContent = f ? `${f.name} (${(f.size / 1024 / 1024).toFixed(2)} MB)` : label.dataset.empty || "";
		});
	}

	return { $, $$, radioGroup, checkGroup, post, showError, markInvalid, fileLabel };
})();
