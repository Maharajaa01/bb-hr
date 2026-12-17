import {
	BarChart3,
	CalendarClock,
	CalendarDays,
	CalendarRange,
	ClipboardCheck,
	ClipboardList,
	FileClock,
	Fingerprint,
	Home,
	IndianRupee,
	type LucideIcon,
	Network,
	UserCircle,
	Users,
	UsersRound,
} from "lucide-vue-next"

import type { SpotName } from "@/components/illustrations/Spot.vue"
import type { QuickLinkTone } from "@/components/ui/QuickLinkTile.vue"

export interface NavItem {
	to: string
	label: string
	icon: LucideIcon
	spot: SpotName
	access?: "employee" | "staff" | "team" | "hr" | "report"
}

/** Every destination, in drawer / quick-link order. Visibility is filtered by role in the shell. */
export const NAV: NavItem[] = [
	{ to: "/", label: "Dashboard", icon: Home, spot: "profile", access: "employee" },
	{ to: "/check-in", label: "Check In/Out", icon: Fingerprint, spot: "checkin", access: "employee" },
	{ to: "/attendance", label: "Attendance", icon: CalendarRange, spot: "attendance", access: "employee" },
	{ to: "/salary", label: "Salary Slip", icon: IndianRupee, spot: "salary", access: "employee" },
	{ to: "/permissions", label: "Leave & Permission", icon: FileClock, spot: "leave", access: "employee" },
	{ to: "/holidays", label: "Holiday List", icon: CalendarDays, spot: "holiday", access: "employee" },
	{ to: "/hierarchy", label: "Company Hierarchy", icon: Network, spot: "directory", access: "staff" },
	{ to: "/directory", label: "Directory", icon: UsersRound, spot: "directory", access: "staff" },
	{ to: "/team", label: "Team Attendance", icon: Users, spot: "team", access: "team" },
	{ to: "/approvals", label: "Approvals", icon: ClipboardCheck, spot: "team", access: "team" },
	{ to: "/check-in-report", label: "Check-in Report", icon: ClipboardList, spot: "team", access: "report" },
	{ to: "/hr", label: "HR Dashboard", icon: BarChart3, spot: "chart", access: "hr" },
	{ to: "/hr/shifts", label: "Shift Planner", icon: CalendarClock, spot: "attendance", access: "hr" },
	{ to: "/profile", label: "My Profile", icon: UserCircle, spot: "profile" },
]

/** Icon-tile colour per destination: shared by the home Quick Links and the "+" action sheet. */
export const NAV_TONES: Record<string, QuickLinkTone> = {
	"/check-in": "brand",
	"/attendance": "success",
	"/salary": "brand",
	"/permissions": "warning",
	"/holidays": "lavender",
	"/hierarchy": "lavender",
	"/directory": "brand",
	"/team": "success",
	"/approvals": "warning",
	"/hr": "lavender",
	"/hr/shifts": "brand",
}
