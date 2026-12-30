(() => {
	const root = root_element.querySelector(".rf");
	if (!root) return;

	const steps = Array.from(root.querySelectorAll(".rf-step"));
	const panels = Array.from(root.querySelectorAll(".rf-panel"));
	const toggleBtn = root.querySelector('[data-action="toggle-play"]');
	const toggleLabel = root.querySelector(".rf-toggle-label");
	const timerSpan = root.querySelector(".rf-timer-bar span");

	const TOTAL = steps.length;
	const DURATION = 3800;
	const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

	let active = 1;
	let playing = !reduced;
	let hovered = false;
	let timer = null;

	function restartTimerBar() {
		if (!timerSpan) return;
		timerSpan.classList.remove("is-running");
		void timerSpan.offsetWidth;
		if (playing && !hovered) timerSpan.classList.add("is-running");
	}

	function setActive(n, fromUser = false) {
		active = ((n - 1 + TOTAL) % TOTAL) + 1;
		root.dataset.active = String(active);

		steps.forEach((el) => {
			const idx = Number(el.dataset.step);
			el.classList.toggle("is-active", idx === active);
			el.classList.toggle("is-passed", idx < active);
		});

		panels.forEach((el) => {
			const isMatch = Number(el.dataset.panel) === active;
			if (isMatch) {
				el.classList.remove("is-active");
				void el.offsetWidth;
				el.classList.add("is-active");
			} else {
				el.classList.remove("is-active");
			}
		});

		restartTimerBar();
		if (fromUser && playing) scheduleNext();
	}

	function stopTimer() {
		if (timer) {
			clearTimeout(timer);
			timer = null;
		}
	}

	function scheduleNext() {
		stopTimer();
		if (!playing || hovered) return;
		timer = setTimeout(() => {
			if (!root.isConnected) {
				stopTimer();
				return;
			}
			setActive(active + 1);
			scheduleNext();
		}, DURATION);
	}

	function syncPlayUI() {
		root.dataset.playing = playing ? "true" : "false";
		root.dataset.running = playing && !hovered ? "true" : "false";
		if (toggleBtn) {
			toggleBtn.setAttribute("aria-label", playing ? "Pause animation" : "Play animation");
		}
		if (toggleLabel) {
			toggleLabel.textContent = playing ? "Pause" : "Play";
		}
	}

	// Hover / focus previews each stage smoothly without losing auto-tour
	steps.forEach((el) => {
		const idx = Number(el.dataset.step);
		const link = el.querySelector("a");
		if (!link) return;
		link.addEventListener("mouseenter", () => {
			hovered = true;
			stopTimer();
			setActive(idx);
			syncPlayUI();
		});
		link.addEventListener("focus", () => {
			hovered = true;
			stopTimer();
			setActive(idx);
			syncPlayUI();
		});
	});

	root.addEventListener("mouseenter", () => {
		hovered = true;
		stopTimer();
		if (timerSpan) timerSpan.classList.remove("is-running");
		syncPlayUI();
	});

	root.addEventListener("mouseleave", () => {
		hovered = false;
		syncPlayUI();
		if (playing) {
			restartTimerBar();
			scheduleNext();
		}
	});

	if (toggleBtn) {
		toggleBtn.addEventListener("click", () => {
			playing = !playing;
			if (!playing) {
				stopTimer();
				if (timerSpan) timerSpan.classList.remove("is-running");
			} else {
				hovered = false;
			}
			syncPlayUI();
			if (playing) {
				restartTimerBar();
				scheduleNext();
			}
		});
	}

	// Desk links open in place; the public form (/job-enquiry) opens in a new tab.
	root.querySelectorAll("a[data-route]").forEach((a) => {
		const route = a.dataset.route;
		a.setAttribute("href", route);
		if (a.target === "_blank") return;
		a.addEventListener("click", (e) => {
			if (e.ctrlKey || e.metaKey || e.shiftKey) return;
			e.preventDefault();
			frappe.router.push_state(route);
		});
	});

	// The "Send Job Enquiry Form" shortcut asks for an email instead of opening a page.
	if (!window.bb_hr_send_enquiry_shortcut) {
		window.bb_hr_send_enquiry_shortcut = true;
		document.addEventListener(
			"click",
			async (e) => {
				const shortcut = e.target.closest && e.target.closest('.shortcut-widget-box[aria-label="Send Job Enquiry Form"]');
				if (!shortcut || shortcut.closest(".edit-mode")) return;
				e.preventDefault();
				e.stopPropagation(); // before the shortcut's own click
				await frappe.require("/assets/bb_academy_hrms/js/send_job_enquiry.js");
				window.bb_hr_send_job_enquiry();
			},
			true,
		);
	}

	// Start animation
	syncPlayUI();
	setActive(1);
	if (playing) scheduleNext();
})();
