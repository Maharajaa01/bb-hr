<script setup lang="ts">
import { AlertTriangle, CalendarCheck, CalendarOff, CalendarX, ChevronRight, CircleCheck, CircleX, Clock4, Hourglass, Plane, Search, Split, UserCheck, Users } from "lucide-vue-next"
import { computed, ref, watch } from "vue"

import { call } from "@/api/client"
import type { SessionKey, TeamOverview, TeamRow, TeamSession } from "@/api/types"
import SessionChips from "@/components/sessions/SessionChips.vue"
import Avatar from "@/components/ui/Avatar.vue"
import Segmented from "@/components/ui/Segmented.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import AppBar from "@/components/ui/AppBar.vue"
import Skeleton from "@/components/ui/Skeleton.vue"
import StatTile from "@/components/ui/StatTile.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import { useResource } from "@/composables/useResource"
import { formatDate, formatTime, isoDate, titleCase } from "@/lib/format"
import { SESSION_HINT, SESSION_LABEL, SESSION_STATUS, SESSION_VERDICT_ORDER, isPartial as isPartialDay } from "@/lib/sessions"
import { useSession } from "@/stores/session"

const session = useSession()
const todayIso = isoDate(new Date())
const date = ref(todayIso)
const department = ref("")
const filter = ref("")
const search = ref("")
/** "" = whole day; otherwise only that session's shifts count (split-shift staff) */
const daySession = ref<"" | SessionKey>("")


const departments = useResource((signal) => call<string[]>("team.get_departments", {}, { signal }))
const { data, error, loading, reload } = useResource((signal) =>
	call<TeamOverview>("team.get_team_overview", { date: date.value, department: department.value }, { signal }),
)
watch([date, department], () => reload())
// tiles differ between whole-day and session views, so a filter from one means nothing in the other
watch(daySession, () => (filter.value = ""))

const isPartial = (r: TeamRow) => isPartialDay(r.sessions)
/** the row's shifts in the chosen session (all of them for the whole day) */
function shownSessions(r: TeamRow): TeamSession[] {
	return daySession.value ? r.sessions.filter((s) => s.session === daySession.value) : r.sessions
}
/** a session's verdict when the employee has several shifts in it: present wins, then upcoming */
function sessionStatus(r: TeamRow): TeamSession["status"] | null {
	const st = new Set(shownSessions(r).map((s) => s.status))
	return SESSION_VERDICT_ORDER.find((k) => st.has(k)) ?? null
}

const inSession = computed(() => (data.value?.rows ?? []).filter((r) => !daySession.value || shownSessions(r).length))
const sessionCounts = computed(() => {
	const c = { present: 0, absent: 0, upcoming: 0, off: 0, no_class: 0, partial: 0 }
	for (const r of inSession.value) {
		const st = sessionStatus(r)
		if (st) c[st] += 1
		if (isPartial(r)) c.partial += 1
	}
	return c
})

const rows = computed(() => {
	const q = search.value.trim().toLowerCase()
	return inSession.value.filter((r) => {
		if (q && !(r.employee_name || "").toLowerCase().includes(q) && !r.employee.toLowerCase().includes(q)) return false
		if (!filter.value) return true
		if (filter.value === "Partial") return isPartial(r)
		if (filter.value.startsWith("s:")) return sessionStatus(r) === filter.value.slice(2)
		if (filter.value === "In Now") return r.currently_in
		if (filter.value === "Late") return r.late_minutes > 0
		if (filter.value === "Present") return ["Present", "Work From Home", "Half Day"].includes(r.status)
		return r.status === filter.value
	})
})

function toggle(f: string) {
	filter.value = filter.value === f ? "" : f
}
</script>

<template>
	<div>
		<AppBar :title="data?.scope === 'company' ? 'Company attendance' : 'Team attendance'" :subtitle="data ? `${formatDate(data.date, { weekday: true })} · ${data.summary.total} employees` : undefined">
		</AppBar>

		<ErrorState v-if="error && !data" :error="error" :retrying="loading" @retry="reload" />
		<template v-else-if="!data">
			<div class="mb-4 grid grid-cols-2 gap-3 sm:grid-cols-5"><Skeleton v-for="i in 5" :key="i" card :lines="2" /></div>
			<Skeleton card :lines="8" />
		</template>
		<template v-else>
			<div class="mb-3 flex flex-wrap items-center gap-x-3 gap-y-1">
				<Segmented class="w-full sm:w-auto [&>button]:flex-1" v-model="daySession" label="Session" :options="[{ value: '', label: 'All day' }, { value: 'morning', label: 'Morning' }, { value: 'afternoon', label: 'Afternoon' }, { value: 'evening', label: 'Evening' }]" />
				<span v-if="daySession" class="text-[13px] text-ink-500">{{ SESSION_HINT[daySession] }} · {{ inSession.length }} {{ inSession.length === 1 ? "employee" : "employees" }}</span>
			</div>

			<div v-if="daySession" class="mb-4 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5" :class="loading ? 'opacity-60' : ''">
				<StatTile clickable :active="filter === 's:present'" :label="`Present (${SESSION_LABEL[daySession].toLowerCase()})`" :value="sessionCounts.present" :icon="CircleCheck" tone="success" @click="toggle('s:present')" />
				<StatTile clickable :active="filter === 's:absent'" :label="`Absent (${SESSION_LABEL[daySession].toLowerCase()})`" :value="sessionCounts.absent" :icon="CircleX" tone="danger" @click="toggle('s:absent')" />
				<StatTile v-if="date === todayIso" clickable :active="filter === 's:upcoming'" label="Yet to start" :value="sessionCounts.upcoming" :icon="Hourglass" tone="neutral" @click="toggle('s:upcoming')" />
				<StatTile clickable :active="filter === 's:off'" label="Leave / holiday" :value="sessionCounts.off" :icon="Plane" tone="info" @click="toggle('s:off')" />
				<StatTile v-if="sessionCounts.no_class" clickable :active="filter === 's:no_class'" label="No class" hint="HR told them there is no class" :value="sessionCounts.no_class" :icon="CalendarOff" tone="neutral" @click="toggle('s:no_class')" />
				<StatTile clickable :active="filter === 'Partial'" label="Partial day" hint="Present in one session, absent in another" :value="sessionCounts.partial" :icon="Split" tone="warning" @click="toggle('Partial')" />
			</div>
			<div v-else class="mb-4 grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7" :class="loading ? 'opacity-60' : ''">
				<StatTile clickable :active="filter === 'Present'" label="Present" :value="data.summary.present + data.summary.half_day" :icon="CalendarCheck" tone="success" @click="toggle('Present')" />
				<StatTile v-if="date === todayIso" clickable :active="filter === 'In Now'" label="In now" :value="data.summary.currently_in" :icon="UserCheck" tone="success" @click="toggle('In Now')" />
				<StatTile clickable :active="filter === 'Late'" label="Late" :value="data.summary.late" :icon="Clock4" tone="warning" @click="toggle('Late')" />
				<StatTile clickable :active="filter === 'On Leave'" label="On leave" :value="data.summary.on_leave" :icon="Plane" tone="info" @click="toggle('On Leave')" />
				<StatTile clickable :active="filter === 'Not Marked'" label="Not marked" :value="data.summary.not_marked" :icon="AlertTriangle" tone="danger" @click="toggle('Not Marked')" />
				<StatTile clickable :active="filter === 'Absent'" label="Absent" :value="data.summary.absent" :icon="CalendarX" tone="danger" @click="toggle('Absent')" />
				<StatTile clickable :active="filter === 'Partial'" label="Partial day" hint="Missed a session" :value="data.summary.partial" :icon="Split" tone="warning" @click="toggle('Partial')" />
			</div>

			<div class="mb-3 flex flex-col gap-2 sm:flex-row">
				<label class="sm:w-44"><span class="sr-only">Date</span><input v-model="date" type="date" class="field" :max="todayIso" /></label>
				<label class="relative flex-1"><span class="sr-only">Search</span>
					<Search class="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-400" />
					<input v-model="search" type="search" class="field pl-9" placeholder="Search by name or ID" />
				</label>
				<label v-if="session.isHr && departments.data.value?.length" class="sm:w-64"><span class="sr-only">Department</span>
					<select v-model="department" class="field"><option value="">All departments</option><option v-for="d in departments.data.value" :key="d" :value="d">{{ d }}</option></select>
				</label>
			</div>

			<div class="card divide-y divide-brand-50" :class="loading ? 'opacity-60' : ''">
				<RouterLink v-for="r in rows" :key="r.employee" :to="`/team/${r.employee}`" class="flex items-center gap-2.5 px-3 py-3 hover:bg-brand-50/60 sm:gap-3 sm:px-4">
					<div class="relative shrink-0"><Avatar :name="r.employee_name" :image="r.image" /><span v-if="r.currently_in" class="absolute -bottom-0.5 -right-0.5 h-3 w-3 rounded-full bg-emerald-500 ring-2 ring-white" aria-label="Checked in now" /></div>
					<div class="min-w-0 flex-1">
						<p class="truncate font-semibold">{{ titleCase(r.employee_name) }}</p>
						<p class="truncate text-sm text-ink-500">
							<template v-if="r.first_in">In {{ formatTime(r.first_in) }}<template v-if="r.last_out"> · Out {{ formatTime(r.last_out) }}</template><template v-if="r.location"> · {{ r.location }}</template></template>
							<template v-else-if="r.holiday !== null">Off today<template v-if="r.holiday && !/^(Sun|Mon|Tues|Wednes|Thurs|Fri|Satur)day$/.test(r.holiday)"> · {{ r.holiday }}</template></template>
							<template v-else>{{ titleCase(r.designation) || r.employee }}</template>
						</p>
						<div class="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 sm:hidden">
							<StatusBadge v-if="!daySession" :status="r.status" />
							<span v-else-if="sessionStatus(r)" class="rounded-full border px-2 py-0.5 text-xs font-semibold" :class="SESSION_STATUS[sessionStatus(r)!].chip">{{ SESSION_STATUS[sessionStatus(r)!].label }}</span>
							<span v-if="r.late_minutes > 0" class="text-xs font-medium text-amber-700">{{ r.late_minutes }} min late</span>
						</div>
						<SessionChips v-if="r.sessions.length > 1 || daySession" class="mt-1.5" :sessions="r.sessions" :focus="daySession" />
					</div>
					<div class="hidden shrink-0 flex-col items-end gap-1 sm:flex">
						<StatusBadge v-if="!daySession" :status="r.status" />
						<span v-else-if="sessionStatus(r)" class="rounded-full border px-2 py-0.5 text-xs font-semibold" :class="SESSION_STATUS[sessionStatus(r)!].chip">{{ SESSION_STATUS[sessionStatus(r)!].label }}</span>
						<span v-if="r.late_minutes > 0" class="text-xs font-medium text-amber-700">{{ r.late_minutes }} min late</span>
					</div>
					<ChevronRight class="h-5 w-5 shrink-0 text-ink-300" />
				</RouterLink>
				<EmptyState v-if="!rows.length" :icon="Users" :title="data.rows.length ? 'No one matches' : 'No team members'" :description="daySession && !inSession.length ? `No one has a ${SESSION_LABEL[daySession].toLowerCase()} shift on this day. Allocate shifts in the Shift planner.` : data.rows.length ? 'Try a different filter or search.' : 'Employees who report to you appear here once HR sets Reports To on their records.'" />
			</div>
		</template>
	</div>
</template>
