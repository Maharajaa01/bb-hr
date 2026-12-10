<script setup lang="ts">
import {
	Briefcase,
	CalendarCheck,
	CalendarDays,
	CalendarX,
	ChevronRight,
	Clock,
	Clock4,
	Fingerprint,
	IndianRupee,
	MoreHorizontal,
	PartyPopper,
	Timer,
} from "lucide-vue-next"
import { computed, ref, watch } from "vue"

import { call } from "@/api/client"
import type { AttendanceHistory, Dashboard } from "@/api/types"
import AttendanceCalendar from "@/components/AttendanceCalendar.vue"
import AppBar from "@/components/ui/AppBar.vue"
import Avatar from "@/components/ui/Avatar.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import MaskedAmount from "@/components/ui/MaskedAmount.vue"
import QuickLinkTile, { type QuickLinkTone } from "@/components/ui/QuickLinkTile.vue"
import Skeleton from "@/components/ui/Skeleton.vue"
import StatTile from "@/components/ui/StatTile.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import { useNav } from "@/composables/useNav"
import { useResource } from "@/composables/useResource"
import { formatDate, formatHours, formatMoney, formatTime, greeting, isoDate, monthLabel, ordinalDate, titleCase } from "@/lib/format"
import { useSession } from "@/stores/session"
import { useUi } from "@/stores/ui"

const session = useSession()
const ui = useUi()
const { items } = useNav()
const { data, error, loading, reload } = useResource((signal) => call<Dashboard>("dashboard.get_dashboard", {}, { signal }))

const now = new Date()
const month = ref(`${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`)
const selectedDay = ref<string | null>(null)
const att = useResource((signal) => {
	const [y, m] = month.value.split("-").map(Number)
	return call<AttendanceHistory>("history.get_attendance_history", { from_date: isoDate(new Date(y, m - 1, 1)), to_date: isoDate(new Date(y, m, 0)), page_length: 31 }, { signal })
})
watch(month, () => att.reload())
const statuses = computed(() => Object.fromEntries((att.data.value?.rows ?? []).map((r) => [r.attendance_date, r.status])))

const TILE_TONES: Record<string, QuickLinkTone> = {
	"/check-in": "brand",
	"/attendance": "success",
	"/salary": "brand",
	"/permissions": "warning",
	"/holidays": "lavender",
	"/directory": "brand",
	"/team": "success",
	"/approvals": "warning",
	"/exceptions": "danger",
	"/hr": "lavender",
	"/hr/shifts": "brand",
}

const tiles = computed(() =>
	items.value
		.filter((i) => i.to !== "/" && i.to !== "/profile")
		.map((i) => ({ ...i, tone: TILE_TONES[i.to] ?? "brand" })),
)

const today = computed(() => data.value?.today)
const checkedIn = computed(() => !!today.value?.checked_in)

const todayStatus = computed(() => {
	const s = today.value
	if (!s) return ""
	if (s.attendance) return s.attendance.status
	if (s.checked_in) return "In Now"
	if (s.logs.length) return "Present"
	if (s.holiday) return "Holiday"
	return "Not Marked"
})

const departmentName = computed(() => session.employee?.department?.replace(/ - BBA$/, "") || "")
</script>

<template>
	<div>
		<AppBar title="Home" :subtitle="ordinalDate(now)" />

		<!-- Today hero & check-in card -->
		<section class="overflow-hidden rounded-2xl border border-ink-200/90 bg-white shadow-card">
			<div class="relative overflow-hidden bg-gradient-to-br from-brand-500 via-brand-600 to-brand-700 px-4 py-4 text-white sm:px-6 sm:py-5">
				<span class="pointer-events-none absolute -right-12 -top-12 h-40 w-40 rounded-full bg-white/10" aria-hidden="true" />
				<span class="pointer-events-none absolute -bottom-14 left-1/3 h-32 w-32 rounded-full bg-white/5" aria-hidden="true" />

				<div class="relative flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
					<div class="flex min-w-0 items-center gap-3.5">
						<Avatar :name="session.displayName" :image="session.employee?.image" size="lg" class="ring-2 ring-white/30" />
						<div class="min-w-0 flex-1">
							<p class="text-xs font-medium text-brand-100">{{ greeting(now) }}</p>
							<h2 class="truncate text-lg font-semibold leading-tight text-white sm:text-xl">{{ titleCase(session.displayName) }}</h2>
							<p class="mt-0.5 flex flex-wrap items-center gap-x-1.5 gap-y-0.5 truncate text-[13px] text-white/85">
								<Briefcase class="h-3.5 w-3.5 shrink-0" />
								<span class="truncate">{{ titleCase(session.employee?.designation) || "Employee" }}</span>
								<span v-if="departmentName" class="hidden text-white/65 sm:inline">· {{ departmentName }}</span>
							</p>
						</div>
						<StatusBadge v-if="todayStatus" :status="todayStatus" class="shrink-0 self-start lg:hidden" />
					</div>

					<div v-if="today" class="flex flex-col gap-2 lg:items-end">
						<div class="hidden lg:flex lg:items-center lg:gap-2">
							<span v-if="today.holiday" class="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-2.5 py-0.5 text-xs font-medium text-white">
								<PartyPopper class="h-3.5 w-3.5" /> {{ today.holiday.weekly_off ? "Weekly off" : today.holiday.description }}
							</span>
							<StatusBadge :status="todayStatus" />
						</div>
						<div v-if="today.holiday" class="flex items-center gap-2 rounded-xl bg-white/15 px-3 py-1.5 text-xs text-white lg:hidden">
							<PartyPopper class="h-3.5 w-3.5 shrink-0" />
							<span class="truncate">{{ today.holiday.weekly_off ? "Weekly off" : today.holiday.description }}</span>
						</div>
						<div class="grid grid-cols-3 gap-2 rounded-xl bg-white/15 px-3 py-2.5 backdrop-blur-sm lg:min-w-[310px]">
							<div>
								<p class="text-[11px] font-medium text-brand-100">First in</p>
								<p class="tabular mt-0.5 text-sm font-semibold text-white sm:text-[15px]">{{ formatTime(today.first_in) }}</p>
							</div>
							<div class="border-l border-white/15 pl-2.5">
								<p class="text-[11px] font-medium text-brand-100">Last out</p>
								<p class="tabular mt-0.5 text-sm font-semibold text-white sm:text-[15px]">{{ formatTime(today.last_out) }}</p>
							</div>
							<div class="border-l border-white/15 pl-2.5">
								<p class="text-[11px] font-medium text-brand-100">Worked</p>
								<p class="tabular mt-0.5 text-sm font-semibold text-white sm:text-[15px]">{{ formatHours(today.worked_hours) }}</p>
							</div>
						</div>
					</div>
					<div v-else-if="!error" class="h-[58px] w-full animate-pulse rounded-xl bg-white/15 lg:w-[310px]" aria-hidden="true" />
				</div>
			</div>

			<div class="flex flex-col gap-3 px-4 py-3.5 sm:flex-row sm:items-center sm:justify-between sm:px-6">
				<div class="min-w-0 text-[13px] text-ink-600">
					<template v-if="today">
						<p class="flex items-center gap-1.5 font-medium text-ink-800">
							<Clock class="h-4 w-4 shrink-0 text-brand-500" />
							<span v-if="today.shift?.name" class="truncate">Shift {{ formatTime(today.shift.start) }} – {{ formatTime(today.shift.end) }}</span>
							<span v-else>No shift assigned</span>
						</p>
						<p v-if="today.late_minutes > 0 || today.logs.length" class="mt-0.5 flex flex-wrap items-center gap-x-2 text-xs text-ink-500">
							<span v-if="today.logs.length">{{ today.logs.length }} punch{{ today.logs.length === 1 ? "" : "es" }} today</span>
							<span v-if="today.late_minutes > 0" class="font-medium text-warning-deep">Arrived {{ today.late_minutes }}m late</span>
						</p>
					</template>
					<p v-else class="text-ink-500">Tap to record your attendance for today.</p>
				</div>

				<RouterLink
					to="/check-in"
					class="inline-flex h-11 w-full shrink-0 items-center justify-center gap-2 rounded-xl px-5 text-[15px] font-medium text-white transition active:scale-[.98] sm:w-auto"
					:class="checkedIn ? 'bg-gradient-to-r from-[#E8456B] to-danger shadow-sm hover:brightness-105' : 'bg-gradient-to-r from-brand-500 to-brand-600 shadow-fab hover:brightness-105'"
				>
					<Fingerprint class="h-5 w-5" stroke-width="2.1" />
					{{ checkedIn ? "Check Out" : "Check In" }}
				</RouterLink>
			</div>
		</section>

		<ErrorState v-if="error && !data" class="mt-5" :error="error" :retrying="loading" @retry="reload" />

		<div class="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,0.9fr)] lg:items-start">
			<!-- Left column: Monthly summary + Quick Links + Upcoming Holidays -->
			<div class="space-y-6">
				<section v-if="data">
					<div class="mb-3 flex items-baseline justify-between">
						<h2 class="section-title">This Month</h2>
						<span class="text-[13px] text-ink-500">{{ data.month.month }}</span>
					</div>
					<div class="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
						<StatTile
							label="Present"
							:value="data.month.present + data.month.half_day"
							:hint="data.month.working_days_so_far ? `of ${data.month.working_days_so_far} days` : undefined"
							:icon="CalendarCheck"
							tone="success"
						/>
						<StatTile label="Hours" :value="formatHours(data.month.total_hours)" :icon="Timer" tone="gold" />
						<StatTile label="Late" :value="data.month.late" :icon="Clock4" tone="warning" />
						<StatTile
							:label="data.month.absent > 0 ? 'Absent' : 'On Leave'"
							:value="data.month.absent > 0 ? data.month.absent : data.month.on_leave"
							:hint="data.month.absent > 0 && data.month.on_leave ? `${data.month.on_leave} on leave` : undefined"
							:icon="CalendarX"
							:tone="data.month.absent > 0 ? 'danger' : 'info'"
						/>
					</div>
				</section>
				<div v-else-if="!error" class="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
					<Skeleton v-for="i in 4" :key="i" card :lines="2" />
				</div>

				<section>
					<div class="mb-3 flex items-center justify-between">
						<h2 class="section-title">Quick Links</h2>
						<button class="grid h-10 w-10 place-items-center rounded-full text-ink-500 hover:bg-ink-100 lg:hidden" aria-label="All pages" @click="ui.drawerOpen = true">
							<MoreHorizontal class="h-5 w-5" />
						</button>
					</div>
					<div class="grid grid-cols-3 gap-2.5 lg:grid-cols-2 xl:grid-cols-3 lg:gap-3">
						<QuickLinkTile v-for="t in tiles" :key="t.to" :to="t.to" :label="t.label" :icon="t.icon" :tone="t.tone" />
					</div>
				</section>

				<section v-if="data?.upcoming_holidays?.length">
					<div class="mb-3 flex items-baseline justify-between">
						<h2 class="section-title">Upcoming Holidays</h2>
						<RouterLink to="/holidays" class="text-[13px] font-medium text-brand-500 hover:text-brand-600">View all</RouterLink>
					</div>
					<div class="card divide-y divide-ink-100 overflow-hidden">
						<RouterLink
							v-for="h in data.upcoming_holidays.slice(0, 3)"
							:key="h.date"
							to="/holidays"
							class="flex items-center gap-3 px-4 py-3 transition hover:bg-ink-50"
						>
							<span class="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-lavender text-lavender-deep">
								<CalendarDays class="h-4 w-4" />
							</span>
							<div class="min-w-0 flex-1">
								<p class="truncate text-[14px] font-medium text-ink-900">{{ h.description || (h.weekly_off ? "Weekly off" : "Holiday") }}</p>
								<p class="text-[12px] text-ink-500">{{ formatDate(h.date, { weekday: true }) }}</p>
							</div>
							<ChevronRight class="h-4 w-4 shrink-0 text-ink-300" />
						</RouterLink>
					</div>
				</section>
			</div>

			<!-- Right column: Salary Slip + Attendance Calendar -->
			<div v-if="data" class="space-y-6">
				<section>
					<div class="mb-3 flex items-baseline justify-between">
						<h2 class="section-title">Salary Slip</h2>
						<RouterLink to="/salary" class="text-[13px] font-medium text-brand-500 hover:text-brand-600">View all</RouterLink>
					</div>
					<div class="space-y-2.5">
						<RouterLink
							v-for="s in data.recent_slips"
							:key="s.name"
							:to="`/salary/${encodeURIComponent(s.name)}`"
							class="card block p-3.5 transition hover:border-brand-300 hover:shadow-lift"
						>
							<div class="flex items-center justify-between gap-2">
								<p class="text-[15px] font-medium text-ink-900">{{ monthLabel(s.start_date) }}</p>
								<span class="inline-flex items-center gap-1.5 text-[13px] font-medium text-success">Submitted<span class="h-2 w-2 rounded-full bg-success" /></span>
							</div>
							<div class="mt-2 flex items-center justify-between gap-2">
								<p class="truncate text-[13px] text-ink-500">{{ formatDate(s.posting_date, { year: false }) }} · {{ s.payment_days }}/{{ s.total_working_days }} days</p>
								<MaskedAmount :amount="s.rounded_total || s.net_pay" :currency="s.currency" />
							</div>
							<p v-if="s.total_deduction" class="mt-1 text-[12px] text-ink-500">Deductions: <span class="text-danger">-{{ formatMoney(s.total_deduction, s.currency) }}</span></p>
						</RouterLink>
						<div v-if="!data.recent_slips.length" class="card flex items-center gap-3.5 p-4">
							<span class="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-50 text-brand-500">
								<IndianRupee class="h-5 w-5" />
							</span>
							<div class="min-w-0">
								<p class="text-[14px] font-medium text-ink-900">No salary slips yet</p>
								<p class="text-[13px] text-ink-500">Slips appear here once HR submits payroll.</p>
							</div>
						</div>
					</div>
				</section>

				<section>
					<div class="mb-3 flex items-baseline justify-between">
						<h2 class="section-title">Attendance</h2>
						<RouterLink to="/attendance" class="text-[13px] font-medium text-brand-500 hover:text-brand-600">View all</RouterLink>
					</div>
					<AttendanceCalendar v-model:month="month" v-model:selected="selectedDay" :statuses="statuses" :loading="att.loading.value" legend />
					<p v-if="selectedDay" class="mt-2 text-center text-[13px] text-ink-500">{{ formatDate(selectedDay, { weekday: true }) }}: {{ statuses[selectedDay] || "Nothing recorded" }}</p>
				</section>
			</div>
			<div v-else-if="!error" class="space-y-6">
				<Skeleton card :lines="3" />
				<Skeleton card :lines="6" />
			</div>
		</div>
	</div>
</template>
