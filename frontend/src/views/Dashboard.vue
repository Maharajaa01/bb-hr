<script setup lang="ts">
import {
	BadgeCheck,
	Briefcase,
	CalendarCheck,
	CalendarX,
	Check,
	ChevronRight,
	ClipboardList,
	Clock,
	Clock4,
	Coffee,
	Fingerprint,
	LogOut,
	MoreHorizontal,
	PartyPopper,
	ScrollText,
	X,
} from "lucide-vue-next"
import { type Component, computed, ref, watch } from "vue"

import { call } from "@/api/client"
import type { AttendanceHistory, Dashboard } from "@/api/types"
import AttendanceCalendar from "@/components/AttendanceCalendar.vue"
import BiometricPendingCard from "@/components/BiometricPendingCard.vue"
import IncompleteProfilesCard from "@/components/IncompleteProfilesCard.vue"
import AppBar from "@/components/ui/AppBar.vue"
import Avatar from "@/components/ui/Avatar.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import QuickLinkTile, { type QuickLinkTone } from "@/components/ui/QuickLinkTile.vue"
import Skeleton from "@/components/ui/Skeleton.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import { useNav } from "@/composables/useNav"
import { NAV_TONES } from "@/layouts/navigation"
import { useResource } from "@/composables/useResource"
import { formatDate, formatHours, formatTime, greeting, isoDate, ordinalDate, titleCase } from "@/lib/format"
import { GAP_KINDS } from "@/lib/gaps"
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
/** late / early exit / in-between dots under each calendar day */
const marks = computed(() => Object.fromEntries((att.data.value?.rows ?? []).map((r) => [r.attendance_date, GAP_KINDS.filter((k) => (r.gaps ?? []).some((g) => g.kind === k))])))

/** Month at a glance is always the current month, whichever month the calendar is showing */
const thisMonth = month.value
const dayCounts = ref<AttendanceHistory["day_summary"] | null>(null)
watch(
	() => att.data.value,
	(d) => {
		if (d?.from_date.startsWith(thisMonth)) dayCounts.value = d.day_summary
	},
	{ immediate: true },
)
/** opens My Attendance for this month, showing only the matching days */
function glanceLink(status: string) {
	return { path: "/attendance", query: { year: now.getFullYear(), month: now.getMonth() + 1, status } }
}
const presentPct = computed(() => {
	const m = data.value?.month
	if (!m?.working_days_so_far) return 0
	return Math.min(100, Math.round(((m.present + m.half_day) / m.working_days_so_far) * 100))
})
/** the four things that cut pay, in plain words; counts come from the dashboard's month breakdown */
const ISSUES = [
	{ key: "absent", label: "Absent", what: "Days you did not come in", one: "day", many: "days", icon: CalendarX, tone: "bg-danger-soft text-danger", filter: "Absent" },
	{ key: "late", label: "Late in", what: "Came in after your shift started", one: "time", many: "times", icon: Clock4, tone: "bg-warning-soft text-warning-deep", filter: "gap:late" },
	{ key: "early", label: "Early out", what: "Left before your shift ended", one: "time", many: "times", icon: LogOut, tone: "bg-brand-50 text-brand-600", filter: "gap:early" },
	{ key: "between", label: "In between", what: "Stepped out during your shift", one: "time", many: "times", icon: Coffee, tone: "bg-lavender text-lavender-deep", filter: "gap:between" },
] as const

type Tile = { to: string; label: string; icon: Component; tone: QuickLinkTone }
const tiles = computed<Tile[]>(() => [
	...items.value
		.filter((i) => i.to !== "/" && i.to !== "/profile")
		.map((i) => ({ to: i.to, label: i.label, icon: i.icon, tone: NAV_TONES[i.to] ?? "brand" })),
	{ to: "/salary-rules", label: "Salary Rules", icon: ScrollText, tone: "warning" },
])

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
								<span v-if="departmentName" class="hidden min-w-0 max-w-full truncate text-white/65 sm:inline">· {{ departmentName }}</span>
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
						<div class="grid grid-cols-3 gap-1.5 rounded-xl bg-white/15 px-2.5 py-2.5 xs:gap-2 xs:px-3 backdrop-blur-sm lg:min-w-[310px]">
							<div>
								<p class="text-[11px] font-medium text-brand-100">First in</p>
								<p class="tabular mt-0.5 whitespace-nowrap text-[13px] font-semibold text-white xs:text-sm sm:text-[15px]">{{ formatTime(today.first_in) }}</p>
							</div>
							<div class="min-w-0 border-l border-white/15 pl-2 xs:pl-2.5">
								<p class="text-[11px] font-medium text-brand-100">Last out</p>
								<p class="tabular mt-0.5 whitespace-nowrap text-[13px] font-semibold text-white xs:text-sm sm:text-[15px]">{{ formatTime(today.last_out) }}</p>
							</div>
							<div class="min-w-0 border-l border-white/15 pl-2 xs:pl-2.5">
								<p class="text-[11px] font-medium text-brand-100">Worked</p>
								<p class="tabular mt-0.5 whitespace-nowrap text-[13px] font-semibold text-white xs:text-sm sm:text-[15px]">{{ formatHours(today.worked_hours) }}</p>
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

		<!-- HR / MD: staff to chase up for biometric registration -->
		<template v-if="session.canViewCheckinReport">
			<BiometricPendingCard class="mt-5" />

			<!-- HR / MD: today's check-in / check-out report -->
			<RouterLink
				to="/check-in-report"
				class="mt-5 flex items-center gap-3 rounded-2xl border border-ink-200/90 bg-white px-4 py-3.5 shadow-card transition hover:bg-ink-50 active:scale-[.99] sm:px-5"
			>
				<span class="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-50 text-brand-600">
					<ClipboardList class="h-5 w-5" />
				</span>
				<span class="min-w-0 flex-1">
					<span class="section-title block">Check In / Check Out Report</span>
					<span class="mt-0.5 block truncate text-[13px] text-ink-500">See who has checked in and out today</span>
				</span>
				<ChevronRight class="h-5 w-5 shrink-0 text-ink-400" />
			</RouterLink>

			<!-- HR / MD: staff whose details are still to be collected -->
			<IncompleteProfilesCard class="mt-5" />
		</template>

		<div class="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,0.9fr)] lg:items-start">
			<!-- Left column: Monthly summary + Quick Links -->
			<div class="space-y-6">
				<!-- this month in one card: perfect vs imperfect days, present, and each thing that cuts pay -->
				<section v-if="data" class="card p-3.5 sm:p-4" aria-labelledby="glance-title">
					<div class="flex items-baseline justify-between gap-2">
						<h2 id="glance-title" class="section-title flex items-center gap-2"><BadgeCheck class="h-5 w-5 text-brand-500" /> Month at a glance</h2>
						<span class="shrink-0 text-[13px] text-ink-500">{{ data.month.month }}</span>
					</div>
					<p class="mt-0.5 text-[12px] text-ink-500">So far this month · tap anything to see those days</p>

					<!-- 1. how the days went -->
					<div class="mt-3 grid grid-cols-2 gap-2">
						<RouterLink :to="glanceLink('day:perfect')" class="rounded-2xl border border-emerald-200 bg-emerald-50/50 p-3 hover:bg-emerald-50">
							<p class="text-[13px] font-semibold text-ink-700">Perfect days</p>
							<span class="tabular mt-1 block text-2xl font-semibold text-emerald-700">{{ dayCounts ? dayCounts.perfect : "–" }}</span>
							<span class="text-[12px] text-ink-600">On time, full shift, never stepped out</span>
						</RouterLink>
						<RouterLink :to="glanceLink('day:imperfect')" class="rounded-2xl border border-red-200 bg-red-50/50 p-3 hover:bg-red-50">
							<p class="text-[13px] font-semibold text-ink-700">Imperfect days</p>
							<span class="tabular mt-1 block text-2xl font-semibold text-red-700">{{ dayCounts ? dayCounts.imperfect : "–" }}</span>
							<span class="text-[12px] text-ink-600">Late, absent, half day, left early or stepped out</span>
						</RouterLink>
					</div>

					<!-- 2. present out of the working days so far -->
					<RouterLink :to="glanceLink('Present')" class="mt-2 block rounded-2xl border border-ink-200 p-3 hover:bg-ink-50">
						<div class="flex items-baseline justify-between gap-2">
							<span class="flex items-center gap-2 text-[13px] font-semibold text-ink-700"><CalendarCheck class="h-4 w-4 text-success" /> Present</span>
							<span class="text-[13px] text-ink-600">
								<b class="tabular text-lg text-ink-900">{{ data.month.present + data.month.half_day }}</b>
								<template v-if="data.month.working_days_so_far"> of {{ data.month.working_days_so_far }} working days</template>
							</span>
						</div>
						<div v-if="data.month.working_days_so_far" class="mt-2 h-2 overflow-hidden rounded-full bg-ink-100" role="progressbar" :aria-valuenow="presentPct" aria-valuemin="0" aria-valuemax="100" aria-label="Days present">
							<div class="h-full rounded-full bg-success" :style="{ width: `${presentPct}%` }" />
						</div>
						<p v-if="data.month.half_day" class="mt-1.5 text-[12px] text-ink-500">Includes {{ data.month.half_day }} half {{ data.month.half_day === 1 ? "day" : "days" }}</p>
					</RouterLink>

					<!-- 3. what cut into the month, with / without permission -->
					<p class="mb-1 mt-4 text-[12px] font-semibold uppercase tracking-wide text-ink-500">What went wrong</p>
					<ul class="divide-y divide-ink-100">
						<li v-for="i in ISSUES" :key="i.key">
							<RouterLink :to="glanceLink(i.filter)" class="-mx-2 flex items-start gap-3 rounded-xl px-2 py-2.5 hover:bg-ink-50">
								<span class="mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-lg" :class="i.tone"><component :is="i.icon" class="h-4 w-4" /></span>
								<span class="min-w-0 flex-1">
									<span class="flex items-baseline justify-between gap-2">
										<span class="font-medium text-ink-800">{{ i.label }}</span>
										<span class="shrink-0 text-[13px] text-ink-500">
											<b class="tabular text-lg" :class="data.month.breakdown[i.key].count ? 'text-ink-900' : 'text-ink-400'">{{ data.month.breakdown[i.key].count }}</b>
											{{ data.month.breakdown[i.key].count === 1 ? i.one : i.many }}
										</span>
									</span>
									<span class="block text-[12px] text-ink-500">{{ i.what }}</span>
									<span v-if="data.month.breakdown[i.key].count" class="mt-1.5 flex flex-wrap gap-1.5 text-[12px]">
										<span class="inline-flex items-center gap-1 rounded-md px-2 py-0.5" :class="data.month.breakdown[i.key].with_permission ? 'bg-success-soft text-success' : 'bg-ink-50 text-ink-400'">
											<Check class="h-3 w-3" stroke-width="3" /><b class="tabular">{{ data.month.breakdown[i.key].with_permission }}</b> with permission
										</span>
										<span class="inline-flex items-center gap-1 rounded-md px-2 py-0.5" :class="data.month.breakdown[i.key].without_permission ? 'bg-danger-soft text-danger' : 'bg-ink-50 text-ink-400'">
											<X class="h-3 w-3" stroke-width="3" /><b class="tabular">{{ data.month.breakdown[i.key].without_permission }}</b> without permission
										</span>
									</span>
								</span>
							</RouterLink>
						</li>
					</ul>

					<!-- what "with / without permission" means for pay -->
					<div class="mt-3 rounded-xl bg-ink-50 px-3 py-2.5 text-[12px] leading-relaxed text-ink-600">
						<p><Check class="inline h-3 w-3 text-success" stroke-width="3" /> <b class="text-ink-800">With permission</b>: you had an approved permission or leave. Normal salary deduction (1×).</p>
						<p class="mt-0.5"><X class="inline h-3 w-3 text-danger" stroke-width="3" /> <b class="text-ink-800">Without permission</b>: nothing was approved. Double deduction (2×).</p>
						<RouterLink to="/salary-rules" class="mt-1 inline-block font-semibold text-brand-600 hover:text-brand-700">See salary rules →</RouterLink>
					</div>
				</section>
				<div v-else-if="!error" class="grid grid-cols-2 gap-2.5 sm:grid-cols-3">
					<Skeleton v-for="i in 6" :key="i" card :lines="3" />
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
			</div>

			<!-- Right column: Attendance Calendar -->
			<div v-if="data" class="space-y-6">
				<section>
					<div class="mb-3 flex items-baseline justify-between">
						<h2 class="section-title">Attendance</h2>
						<RouterLink to="/attendance" class="text-[13px] font-medium text-brand-500 hover:text-brand-600">View all</RouterLink>
					</div>
					<AttendanceCalendar v-model:month="month" v-model:selected="selectedDay" :statuses="statuses" :marks="marks" :loading="att.loading.value" legend />
					<p v-if="selectedDay" class="mt-2 text-center text-[13px] text-ink-500">{{ formatDate(selectedDay, { weekday: true }) }}: {{ statuses[selectedDay] || "Nothing recorded" }}</p>
				</section>
			</div>
			<div v-else-if="!error" class="space-y-6">
				<Skeleton card :lines="6" />
			</div>
		</div>
	</div>
</template>
