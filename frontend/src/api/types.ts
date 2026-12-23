export interface SessionInfo {
	user: { name: string; full_name: string; image: string | null } | null
	employee: {
		name: string
		employee_name: string
		first_name: string | null
		designation: string | null
		department: string | null
		company: string
		image: string | null
		status: string
		date_of_joining: string | null
	} | null
	roles?: {
		is_employee: boolean
		is_manager: boolean
		is_hr: boolean
		team_size: number | null
		/** Managing Director, HR Manager, System Manager */
		checkin_report?: boolean
		/** HR Manager, System Manager: may add a check-in manually */
		manual_checkin?: boolean
		/** Managing Director (or Administrator): may open other employees' salary slips */
		salary_all?: boolean
	}
	today?: string
	desk_access?: boolean
}

export interface PunchLog {
	name: string
	log_type: "IN" | "OUT"
	time: string
	location: string | null
	distance: number | null
}

export interface OfficeLocation {
	name: string
	latitude: number
	longitude: number
	radius: number
}

export interface Holiday {
	date: string
	description: string
	weekly_off: number
}

export interface AttendanceStatus {
	employee: string
	employee_name: string
	date: string
	server_time: string
	logs: PunchLog[]
	checked_in: boolean
	next_action: "IN" | "OUT"
	first_in: string | null
	last_out: string | null
	worked_hours: number
	late_minutes: number
	shift: { name?: string; start?: string; end?: string; grace_minutes?: number }
	holiday: Holiday | null
	attendance: { name: string; status: string; working_hours: number; in_time: string | null; out_time: string | null; leave_type: string | null } | null
	rules: {
		geofence: boolean
		require_photo: boolean
		max_accuracy: number
		accuracy_tolerance: number
		min_gap_seconds: number
		/** Absent on servers that predate face check-in. */
		face?: { enabled: boolean; liveness: boolean; enrolled: boolean; complete?: boolean }
		locations: OfficeLocation[]
	}
}

export type FaceSide = "left" | "right"

export interface FaceChallenge {
	enabled: boolean
	token: string
	/** Head turns this scan must show, in order: both sides when enrolling (a complete scan), one at random for liveness. */
	turns: FaceSide[]
	liveness: boolean
	enrolled: boolean
	/** The enrolment already has its left and right views. */
	complete: boolean
	expires_in: number
}

/** What the punch sends as `face`; `preview` stays on the device. */
export interface FaceScanResult {
	token: string
	front: string[]
	turns: Partial<Record<FaceSide, string[]>>
	preview: string
}

export interface PunchResult {
	ok: boolean
	replayed: boolean
	checkin: string
	log_type: "IN" | "OUT"
	time: string
	location: string | null
	distance: number | null
	attendance: string | null
	warning: string | null
	face_status?: "Verified" | "Enrolled" | null
	message: string
}

export interface Summary {
	present: number
	absent: number
	half_day: number
	on_leave: number
	late: number
	total_hours: number
	marked: number
}

export interface SalarySlipRow {
	name: string
	employee: string
	employee_name: string
	start_date: string
	end_date: string
	posting_date: string
	currency: string
	gross_pay: number
	total_deduction: number
	net_pay: number
	rounded_total: number
	payment_days: number
	total_working_days: number
	salary_structure: string
}

export interface BreakdownCount {
	count: number
	with_permission: number
	without_permission: number
	minutes: number
}

export interface MonthBreakdown {
	absent: BreakdownCount
	late: BreakdownCount
	early: BreakdownCount
	between: BreakdownCount
}

export interface Dashboard {
	today: AttendanceStatus
	month: Summary & { month: string; working_days_so_far: number; holidays_so_far: number; breakdown: MonthBreakdown }
	upcoming_holidays: Holiday[]
	recent_slips: SalarySlipRow[]
}

export interface HistoryPunch {
	name: string
	log_type: "IN" | "OUT"
	time: string
	location: string | null
	has_photo: boolean
}

export interface AttendanceRow {
	name: string
	attendance_date: string
	status: string
	working_hours: number
	in_time: string | null
	out_time: string | null
	late_entry: number
	early_exit: number
	leave_type: string | null
	shift: string | null
	punches: HistoryPunch[]
	/** one entry per shift in force that day, earliest first */
	sessions: TeamSession[]
	/** late arrival / early exit / away-in-between time that day, past time only */
	gaps: AttendanceGap[]
	/** present with no late / early exit / in between / missed shift */
	perfect: boolean
	/** absent, half day, or present with any of those */
	imperfect: boolean
	/** an approved permission request covers this day */
	permission: boolean
}

export type GapKind = "late" | "early" | "between"
export interface AttendanceGap {
	kind: GapKind
	/** "4:30 PM" */
	from: string
	to: string
	minutes: number
	/** minutes covered by an approved permission */
	permitted: number
	session: string
}

export interface SessionSummary {
	/** only sessions the employee had a shift in */
	sessions: { session: SessionKey; label: string; present: number; absent: number; off: number; upcoming: number; no_class: number }[]
	/** days present in one session, absent in another */
	partial: number
}

export interface AttendanceHistory {
	employee: string
	employee_name: string
	designation: string | null
	department: string | null
	image: string | null
	from_date: string
	to_date: string
	rows: AttendanceRow[]
	total: number
	page: number
	page_length: number
	summary: Summary
	session_summary: SessionSummary
	/** days in the rows with each kind of gap */
	gap_summary: Record<GapKind, number>
	/** day counts over the rows: perfect vs imperfect, and why */
	day_summary: { perfect: number; imperfect: number; late: number; absent: number; half_day: number; permission: number }
	/** current and upcoming shift allocations */
	shifts: PlannerShift[]
	/** weekdays they come in, Monday = 0 … Sunday = 6 */
	work_days: number[]
	/** Employee's default shift, used by HRMS on days without an allocation */
	default_shift: { name: string; start: string; end: string } | null
	today: string
}

export interface SalarySlipList {
	employee: string
	employee_name: string
	rows: SalarySlipRow[]
	total: number
	page: number
	page_length: number
	years: number[]
}

export interface SalaryLine {
	component: string
	abbr: string
	amount: number
}

export interface PermissionGap {
	kind: "late" | "early" | "between" | "missed"
	label: string
	start: string
	end: string
	minutes: number
	permitted: number
	unpermitted: number
	session: string
}

export interface PermissionDay {
	date: string
	status: string
	absent_penalty: number
	permitted: number
	unpermitted: number
	/** minutes of No Class sessions cut at 1x */
	no_class?: number
	note: string
	gaps: PermissionGap[]
}

export interface PermissionDeductions {
	absent_days: number
	permitted_minutes: number
	unpermitted_minutes: number
	no_class_minutes?: number
	daily_rate: number
	days: PermissionDay[]
}

export interface SalarySlipDetail {
	name: string
	employee: string
	employee_name: string
	designation: string | null
	department: string | null
	company: string
	start_date: string
	end_date: string
	posting_date: string
	currency: string
	salary_structure: string
	payroll_frequency: string
	total_working_days: number
	payment_days: number
	absent_days: number
	leave_without_pay: number
	earnings: SalaryLine[]
	deductions: SalaryLine[]
	permission_deductions: PermissionDeductions | null
	gross_pay: number
	total_deduction: number
	net_pay: number
	rounded_total: number
	total_in_words: string | null
	bank_name: string | null
	bank_account_no: string | null
}

export interface HolidayCalendar {
	employee: string
	employee_name: string
	holiday_list: string | null
	year: number
	holidays: Holiday[]
	upcoming: Holiday[]
	/** one session off, the rest of the day worked (e.g. full-time staff: morning off on Thaipoosam) */
	session_holidays: SessionHoliday[]
}

export interface SessionHoliday {
	date: string
	description: string
	session: "Morning" | "Afternoon" | "Evening"
}

export interface TeamRow {
	employee: string
	employee_name: string
	designation: string | null
	department: string | null
	image: string | null
	status: string
	holiday: string | null
	first_in: string | null
	last_out: string | null
	currently_in: boolean
	punches: number
	location: string | null
	late_minutes: number
	working_hours: number | null
	leave_type: string | null
	/** one entry per shift in force that day, earliest first */
	sessions: TeamSession[]
}

export type SessionKey = "morning" | "afternoon" | "evening"

export interface TeamSession {
	session: SessionKey
	shift_type: string
	start: string
	end: string
	/** no_class: HR told them there is no class in this session (unpaid, no penalty) */
	status: "present" | "absent" | "upcoming" | "off" | "no_class"
	first_in: string | null
}

export interface TeamSummary {
	total: number
	present: number
	half_day: number
	on_leave: number
	absent: number
	holiday: number
	not_marked: number
	currently_in: number
	late: number
	/** present in one session, absent in another */
	partial: number
}

export interface TeamOverview {
	date: string
	scope: "team" | "company"
	summary: TeamSummary
	rows: TeamRow[]
}

export interface HrOverview {
	date: string
	summary: TeamSummary
	trend: { date: string; present: number; absent: number; on_leave: number }[]
	departments: { department: string; total: number; present: number }[]
	setup: {
		employees_without_user: number
		employees_without_manager: number
		office_locations: number
		geofence: boolean
		require_photo: boolean
	}
}

export interface DirectoryRow {
	name: string
	employee_name: string
	designation: string | null
	department: string | null
	image: string | null
	reports_to: string | null
	reports_to_name: string | null
	date_of_joining: string | null
	/** Mobile number, visible to every directory viewer for the Call button. */
	cell_number: string | null
	company_email?: string | null
	has_login?: boolean
	/** Caller may open this employee's attendance (own record, their reports, or HR). */
	can_view_attendance?: boolean
}

export interface Directory {
	rows: DirectoryRow[]
	total: number
	page: number
	page_length: number
	is_hr?: boolean
	/** Managing Director only: show each row's salary slip link */
	can_view_salaries?: boolean
}

export interface StaffBrief {
	name: string
	employee_name: string
	designation: string | null
	image: string | null
}

/** One staff member opened from the directory. Personal fields come only when `full` (HR or self). */
export interface StaffProfile {
	employee: {
		name: string
		employee_name: string
		designation: string | null
		department: string | null
		branch: string | null
		company: string | null
		image: string | null
		date_of_joining: string | null
		cell_number: string | null
		hierarchy_title: string | null
		hierarchy_group: string | null
		employment_type?: string | null
		grade?: string | null
		gender?: string | null
		date_of_birth?: string | null
		blood_group?: string | null
		company_email?: string | null
		personal_email?: string | null
		current_address?: string | null
		person_to_be_contacted?: string | null
		emergency_phone_number?: string | null
		relation?: string | null
		has_login?: boolean
	}
	manager: StaffBrief | null
	reports: StaffBrief[]
	is_self: boolean
	full: boolean
	is_hr: boolean
	can_view_salary: boolean
	can_view_attendance: boolean
}

// ---------------------------------------------------------------- shift planner
export interface PlannerShift {
	assignment: string
	shift_type: string
	/** "HH:MM", 24 h; end <= start means the shift runs past midnight */
	start: string
	end: string
	/** working sessions: two for a split shift ("6:15 AM - 7:45 AM & 4:30 PM - 9:30 PM") */
	sessions?: { start: string; end: string }[]
	from_date: string
	to_date: string | null
}

export interface PlannerEmployee {
	name: string
	employee_name: string
	designation: string | null
	department: string | null
	image: string | null
	shifts: PlannerShift[]
	/** weekdays they come in, Monday = 0 … Sunday = 6 (from their holiday list's weekly offs) */
	work_days: number[]
}

export interface PlannerShiftType {
	name: string
	start: string
	end: string
	employees: string[]
}

export interface ShiftPlanner {
	today: string
	employees: PlannerEmployee[]
	shift_types: PlannerShiftType[]
	departments: string[]
	multiple_allowed: boolean
}

export interface ShiftConflict {
	employee: string
	employee_name: string
	conflicts: { assignment: string; shift_type: string; start: string; end: string; from_date: string; to_date: string | null }[]
}

export interface ShiftSaveResult {
	ok: boolean
	conflicts?: ShiftConflict[]
	created?: number
	shift_type?: string
	enabled_multiple?: boolean
	message?: string
	name?: string
}

export type PermissionType = "Leave" | "Late Arrival" | "Early Exit" | "In Between"
export type PermissionStatus = "Pending" | "Approved" | "Rejected" | "Cancelled"

export interface PermissionRequest {
	name: string
	employee: string
	employee_name: string
	department: string | null
	permission_type: PermissionType
	status: PermissionStatus
	informed: boolean
	from_date: string
	to_date: string | null
	days: number
	session: string | null
	from_time: string | null
	to_time: string | null
	minutes: number
	reason: string
	approver: string | null
	decided_on: string | null
	approver_remarks: string | null
	creation: string
	can_decide?: boolean
}

export interface ShiftSession {
	start: string
	end: string
	label: string
	minutes: number
	shift_type: string
}

export interface DaySessions {
	date: string
	holiday: string | null
	sessions: ShiftSession[]
}

export interface PermissionSummary {
	active: boolean
	rules_from: string | null
	month: string
	totals: { absent_days: number; permitted_minutes: number; unpermitted_minutes: number; no_class_minutes?: number; no_class_days?: number } | null
	days: PermissionDay[]
}

export interface SessionReportPerson {
	employee: string
	employee_name: string
	designation: string | null
	department: string | null
	image: string | null
	shifts: { start: string; end: string; shift_type: string }[]
	first_in: string | null
	/** how the counted check-in was made; null unless checked in */
	source: CheckinSource | null
	day_status: string
	leave_type: string | null
	holiday: string | null
	/** set in the no_class bucket: why, and which HR user marked it */
	no_class: { reason: string | null; marked_by: string | null } | null
}

export type CheckinSource = "Mobile" | "Biometric" | "Manual"

export interface SessionReportGroup {
	session: SessionKey
	label: string
	checked_in: SessionReportPerson[]
	not_checked_in: SessionReportPerson[]
	upcoming: SessionReportPerson[]
	/** HR told them there is no class this session */
	no_class: SessionReportPerson[]
	off: SessionReportPerson[]
	by_source: Record<CheckinSource, number>
}

export interface SessionReport {
	date: string
	can_mark: boolean
	sessions: SessionReportGroup[]
	/** active employees with no shift that day (not in any session) */
	no_shift: number
}

export interface BiometricPendingPerson {
	employee: string
	employee_name: string
	designation: string | null
	department: string | null
	image: string | null
	/** the user ID on the terminal (Attendance Device ID) */
	device_id: string | null
	date_of_joining: string | null
	/** HR only */
	cell_number: string | null
	mobile_checkins: number
	last_checkin: string | null
}

export interface BiometricUnregistered {
	/** false when no biometric device is enabled; the list is then empty */
	device: boolean
	total: number
	registered: number
	employees: BiometricPendingPerson[]
}

export interface IncompleteProfilePerson {
	employee: string
	employee_name: string
	designation: string | null
	image: string | null
	/** HR only */
	cell_number: string | null
	/** labels of the details still to collect */
	missing: string[]
}

export interface IncompleteProfiles {
	total: number
	complete: number
	/** every detail that is checked, in display order */
	fields: string[]
	employees: IncompleteProfilePerson[]
}

export interface ManualCheckinResult {
	ok: boolean
	checkins: string[]
	attendance: string | null
	warning: string | null
	message: string
}

// ---------------------------------------------------------------- company hierarchy
export interface HierarchyRow {
	name: string
	employee_name: string
	designation: string | null
	image: string | null
	/** Active employee this one sits under on the chart, or null. */
	parent: string | null
	/** Role shown on the chart, e.g. "Teaching Incharge 1". */
	title: string | null
	/** Box on the chart, e.g. "Subject Staffs"; siblings with the same group sit together. */
	group_name: string | null
	sort_order: number | null
}
