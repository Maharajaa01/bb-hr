import { flushPromises, mount } from "@vue/test-utils"
import { createPinia, setActivePinia } from "pinia"
import { beforeEach, describe, expect, it, vi } from "vitest"
import { createMemoryHistory, createRouter } from "vue-router"

import { useSession } from "@/stores/session"
import Dashboard from "@/views/Dashboard.vue"

const DASHBOARD_PAYLOAD = {
	today: {
		employee: "HR-EMP-00001",
		employee_name: "Asha Kumar",
		date: "2026-12-10",
		server_time: "2026-12-10 09:30:00",
		logs: [{ name: "CHK-1", log_type: "IN", time: "2026-12-10 09:02:00", location: "Main Campus", distance: 12 }],
		checked_in: true,
		next_action: "OUT",
		first_in: "2026-12-10 09:02:00",
		last_out: null,
		worked_hours: 4.5,
		late_minutes: 0,
		shift: { name: "Morning", start: "09:00:00", end: "18:00:00", grace_minutes: 10 },
		holiday: null,
		attendance: null,
		rules: { geofence: true, require_photo: false, max_accuracy: 200, accuracy_tolerance: 50, min_gap_seconds: 60, locations: [] },
	},
	month: {
		present: 8,
		absent: 0,
		half_day: 0,
		on_leave: 1,
		late: 1,
		total_hours: 68.5,
		marked: 9,
		month: "December 2026",
		working_days_so_far: 9,
		holidays_so_far: 1,
	},
	upcoming_holidays: [{ date: "2026-12-25", description: "Christmas", weekly_off: 0 }],
	recent_slips: [
		{
			name: "Sal Slip/HR-EMP-00001/0001",
			employee: "HR-EMP-00001",
			employee_name: "Asha Kumar",
			start_date: "2026-11-01",
			end_date: "2026-11-30",
			posting_date: "2026-11-30",
			currency: "INR",
			gross_pay: 50000,
			total_deduction: 2000,
			net_pay: 48000,
			rounded_total: 48000,
			payment_days: 30,
			total_working_days: 30,
			salary_structure: "Standard",
		},
	],
}

function json(body: unknown) {
	return new Response(JSON.stringify(body), { status: 200, headers: { "Content-Type": "application/json" } })
}

async function mountDashboard() {
	const pinia = createPinia()
	setActivePinia(pinia)
	const session = useSession()
	session.loaded = true
	session.info = {
		user: { name: "asha@example.com", full_name: "Asha Kumar", image: null },
		employee: {
			name: "HR-EMP-00001",
			employee_name: "Asha Kumar",
			first_name: "Asha",
			designation: "Senior Instructor",
			department: "Academics - BBA",
			company: "Black Building Academy",
			image: null,
			status: "Active",
			date_of_joining: "2024-01-10",
		},
		roles: { is_employee: true, is_manager: false, is_hr: false, team_size: null },
	}

	const router = createRouter({
		history: createMemoryHistory(),
		routes: [
			{ path: "/", component: Dashboard },
			{ path: "/check-in", component: { template: "<div/>" } },
			{ path: "/attendance", component: { template: "<div/>" } },
			{ path: "/salary", component: { template: "<div/>" } },
			{ path: "/salary/:name(.*)", component: { template: "<div/>" } },
			{ path: "/permissions", component: { template: "<div/>" } },
			{ path: "/holidays", component: { template: "<div/>" } },
		],
	})
	await router.push("/")
	const wrapper = mount(Dashboard, { global: { plugins: [pinia, router] } })
	await flushPromises()
	return wrapper
}

beforeEach(() => {
	vi.stubGlobal(
		"fetch",
		vi.fn(async (url: string) => {
			if (url.includes("dashboard.get_dashboard")) return json({ message: DASHBOARD_PAYLOAD })
			if (url.includes("history.get_attendance_history")) {
				return json({ message: { rows: [{ attendance_date: "2026-12-10", status: "Present" }] } })
			}
			return json({ message: null })
		}),
	)
})

describe("Dashboard", () => {
	it("renders the clean hero, today metrics, quick links, slips, and holidays without Skyline/Spot illustrations", async () => {
		const w = await mountDashboard()
		const text = w.text()

		expect(text).toContain("Asha Kumar")
		expect(text).toContain("Senior Instructor")
		expect(text).toContain("9:02 AM")
		expect(text).toContain("4h 30m")
		expect(text).toContain("Check Out")
		expect(text).toContain("December 2026")
		expect(text).not.toContain("68h 30m")
		expect(text).toContain("November 2026")
		expect(text).toContain("Christmas")

		expect(w.find('[aria-label="Chennai city skyline"]').exists()).toBe(false)
		expect(w.findAll("img").filter((img) => (img.attributes("src") ?? "").includes("illustrations/"))).toHaveLength(0)
	})

	it("renders a compact empty state when there are no recent salary slips", async () => {
		vi.stubGlobal(
			"fetch",
			vi.fn(async (url: string) => {
				if (url.includes("dashboard.get_dashboard")) {
					return json({ message: { ...DASHBOARD_PAYLOAD, recent_slips: [] } })
				}
				return json({ message: { rows: [] } })
			}),
		)
		const w = await mountDashboard()
		expect(w.text()).toContain("No salary slips yet")
		expect(w.findAll("img").filter((img) => (img.attributes("src") ?? "").includes("illustrations/"))).toHaveLength(0)
	})
})
