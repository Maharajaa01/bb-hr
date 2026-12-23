import { createRouter, createWebHistory, type RouteRecordRaw } from "vue-router"

import { useSession } from "@/stores/session"

declare module "vue-router" {
	interface RouteMeta {
		title?: string
		public?: boolean
		/** employee: needs a linked, active Employee. team: HR, MD, Senior Manager or Manager. hr: HR only. */
		access?: "employee" | "staff" | "team" | "hr" | "report" | "salary"
	}
}

const routes: RouteRecordRaw[] = [
	{ path: "/login", name: "login", component: () => import("@/views/Login.vue"), meta: { public: true, title: "Sign in" } },
	{
		path: "/",
		component: () => import("@/layouts/AppShell.vue"),
		children: [
			{ path: "", name: "home", component: () => import("@/views/Dashboard.vue"), meta: { access: "employee", title: "Home" } },
			{ path: "check-in", name: "check-in", component: () => import("@/views/CheckIn.vue"), meta: { access: "employee", title: "Check in" } },
			{ path: "attendance", name: "attendance", component: () => import("@/views/AttendanceHistory.vue"), meta: { access: "employee", title: "My attendance" } },
			{ path: "salary", name: "salary", component: () => import("@/views/SalarySlips.vue"), meta: { access: "employee", title: "Salary slips" } },
			{ path: "salary/:name(.*)", name: "salary-slip", component: () => import("@/views/SalarySlipDetail.vue"), props: true, meta: { title: "Payslip" } },
			{ path: "permissions", name: "permissions", component: () => import("@/views/Permissions.vue"), meta: { access: "employee", title: "Leave & permission" } },
			{ path: "approvals", name: "approvals", component: () => import("@/views/Approvals.vue"), meta: { access: "team", title: "Approvals" } },
			{ path: "salary-rules", name: "salary-rules", component: () => import("@/views/SalaryRules.vue"), meta: { access: "employee", title: "Salary Rules" } },
			{ path: "holidays", name: "holidays", component: () => import("@/views/Holidays.vue"), meta: { access: "employee", title: "Holidays" } },
			{ path: "hierarchy", name: "hierarchy", component: () => import("@/views/Hierarchy.vue"), meta: { access: "staff", title: "Company hierarchy" } },
			{ path: "team", name: "team", component: () => import("@/views/Team.vue"), meta: { access: "team", title: "Team attendance" } },
			{ path: "team/:employee", name: "team-member", component: () => import("@/views/AttendanceHistory.vue"), props: true, meta: { access: "team", title: "Attendance" } },
			{ path: "directory", name: "directory", component: () => import("@/views/Directory.vue"), meta: { access: "staff", title: "Directory" } },
			{ path: "directory/:employee", name: "staff-profile", component: () => import("@/views/StaffProfile.vue"), props: true, meta: { access: "staff", title: "Staff information" } },
			{ path: "hr", name: "hr", component: () => import("@/views/HrDashboard.vue"), meta: { access: "hr", title: "HR dashboard" } },
			{ path: "check-in-report", name: "check-in-report", component: () => import("@/views/CheckinReport.vue"), meta: { access: "report", title: "Check-in report" } },
			{ path: "biometric-pending", name: "biometric-pending", component: () => import("@/views/BiometricPending.vue"), meta: { access: "report", title: "Biometric not registered" } },
			{ path: "incomplete-profiles", name: "incomplete-profiles", component: () => import("@/views/IncompleteProfiles.vue"), meta: { access: "report", title: "Employee Incomplete Report" } },
			{ path: "hr/shifts", name: "hr-shifts", component: () => import("@/views/ShiftPlanner.vue"), meta: { access: "hr", title: "Shift planner" } },
			{ path: "hr/salary/:employee", name: "hr-salary", component: () => import("@/views/SalarySlips.vue"), props: true, meta: { access: "salary", title: "Salary slips" } },
			{ path: "profile", name: "profile", component: () => import("@/views/Profile.vue"), meta: { title: "Profile" } },
			{ path: "no-employee", name: "no-employee", component: () => import("@/views/NoEmployee.vue"), meta: { title: "Account not linked" } },
			{ path: "forbidden", name: "forbidden", component: () => import("@/views/Forbidden.vue"), meta: { title: "Not allowed" } },
			{ path: ":pathMatch(.*)*", name: "not-found", component: () => import("@/views/NotFound.vue"), meta: { title: "Not found" } },
		],
	},
]

export const router = createRouter({
	history: createWebHistory("/bbhr/"),
	routes,
	scrollBehavior: (_to, _from, saved) => saved ?? { top: 0 },
})

router.beforeEach(async (to) => {
	const session = useSession()
	try {
		await session.load()
	} catch {
		// offline on first load: let the shell render its offline state
		if (!to.meta.public) return true
	}

	if (to.meta.public) {
		return session.isLoggedIn && to.name === "login" ? { name: "home" } : true
	}
	if (!session.isLoggedIn) {
		return { name: "login", query: to.fullPath !== "/" ? { redirect: to.fullPath } : {} }
	}

	const access = to.meta.access
	if (access === "employee" && !session.isEmployee) {
		// HR/admin users without an employee record land on the HR dashboard instead
		if (to.name === "home" && session.isHr) return { name: "hr" }
		return { name: "no-employee" }
	}
	// any active employee, or an HR/admin account without an employee record
	if (access === "staff" && !session.isEmployee && !session.isHr) return { name: "no-employee" }
	if (access === "team" && !session.hasTeamAccess) return { name: "forbidden" }
	if (access === "hr" && !session.isHr) return { name: "forbidden" }
	if (access === "report" && !session.canViewCheckinReport) return { name: "forbidden" }
	// another employee's salary slips: Managing Director only
	if (access === "salary" && !session.canViewAllSalaries) return { name: "forbidden" }
	return true
})

router.afterEach((to) => {
	document.title = to.meta.title ? `${to.meta.title} · BB HRMS` : "BB HRMS"
})

/**
 * After a deploy the old build's screen files are deleted, so a tab opened before the
 * deploy cannot load the next screen and taps silently do nothing. Load the new build
 * by opening the target page directly - once per target, so a real outage cannot loop.
 */
const CHUNK_ERROR = /Failed to fetch dynamically imported module|error loading dynamically imported module|Importing a module script failed|Unable to preload CSS/i
router.onError((error, to) => {
	if (!CHUNK_ERROR.test(String((error as Error)?.message ?? error))) return
	const target = router.resolve(to).href
	const key = "bbhr-chunk-reload"
	if (sessionStorage.getItem(key) === target) return
	sessionStorage.setItem(key, target)
	window.location.assign(target)
})
router.afterEach(() => sessionStorage.removeItem("bbhr-chunk-reload"))
