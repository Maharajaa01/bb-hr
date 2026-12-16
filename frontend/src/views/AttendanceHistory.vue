<script setup lang="ts">
import { BadgeCheck, CalendarCheck, CalendarClock, CalendarX, Camera, Clock4, ListFilter, Plane, Plus, Split, Sun, Sunrise, Sunset } from "lucide-vue-next"
import { useMediaQuery } from "@vueuse/core"
import { computed, ref, watch } from "vue"
import { useRoute, useRouter } from "vue-router"

import { call, fileUrl } from "@/api/client"
import type { AttendanceHistory, AttendanceRow, GapKind, PlannerEmployee, PlannerShift, PlannerShiftType, SessionKey, TeamSession } from "@/api/types"
import AttendanceCalendar from "@/components/AttendanceCalendar.vue"
import GapChips from "@/components/sessions/GapChips.vue"
import SessionChips from "@/components/sessions/SessionChips.vue"
import AllocateSheet from "@/components/shifts/AllocateSheet.vue"
import DayTimeline from "@/components/shifts/DayTimeline.vue"
import EditShiftSheet from "@/components/shifts/EditShiftSheet.vue"
import ShiftList from "@/components/shifts/ShiftList.vue"
import AppBar from "@/components/ui/AppBar.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import HeaderTabs from "@/components/ui/HeaderTabs.vue"
import IconButton from "@/components/ui/IconButton.vue"
import LogTable from "@/components/ui/LogTable.vue"
import Segmented from "@/components/ui/Segmented.vue"
import Skeleton from "@/components/ui/Skeleton.vue"
import StatCard from "@/components/ui/StatCard.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import { useResource } from "@/composables/useResource"
import { clock, formatDate, formatHours, formatTime, isoDate, parseLocal, titleCase } from "@/lib/format"
import { GAP_KINDS, GAP_META } from "@/lib/gaps"
import { SESSION_HINT, SESSION_LABEL, isPartial } from "@/lib/sessions"
import { minutesLabel, time12, timeRange, workedMinutes } from "@/lib/shifts"
import { useSession } from "@/stores/session"
import { useToasts } from "@/stores/toast"

const props = defineProps<{ employee?: string }>()
const route = useRoute()
const router = useRouter()
const session = useSession()

const now = new Date()
const pad = (n: number) => String(n).padStart(2, "0")
const q = route.query
const month = ref<string>(q.year && q.month && Number(q.month) > 0 ? `${q.year}-${pad(Number(q.month))}` : `${now.getFullYear()}-${pad(now.getMonth() + 1)}`)
const status = ref<string>(typeof q.status === "string" ? q.status : "")
/** Morning / Afternoon / Evening: narrows every count, the calendar and the day list to that shift */
const shiftKey = ref<SessionKey | "">(typeof q.shift === "string" && q.shift in SESSION_LABEL ? (q.shift as SessionKey) : "")
const view = ref<"calendar" | "list">("calendar")
const showFilter = ref(false)
const selected = ref<string | null>(null)
// desktop has room for the month's punches next to the calendar
const isDesktop = useMediaQuery("(min-width: 1024px)")

const range = computed(() => {
	const [y, m] = month.value.split("-").map(Number)
	return { y, m, from: isoDate(new Date(y, m - 1, 1)), to: isoDate(new Date(y, m, 0)) }
})

// one request per month: the calendar needs every day of it
const { data, error, loading, reload } = useResource((signal) =>
	call<AttendanceHistory>("history.get_attendance_history", { employee: props.employee, from_date: range.value.from, to_date: range.value.to, page: 1, page_length: 31 }, { signal }),
)
watch(month, () => {
	selected.value = null
	void reload()
	router.replace({ query: { ...route.query, year: range.value.y, month: range.value.m } })
})

// ---- shift filter (Morning / Afternoon / Evening)
/** the day's verdict for one session: present wins over absent if the person has two shifts in it */
function verdictFor(r: AttendanceRow, key: SessionKey): TeamSession["status"] | null {
	const st = new Set(r.sessions.filter((s) => s.session === key).map((s) => s.status))
	return (["present", "upcoming", "absent", "off"] as const).find((v) => st.has(v)) ?? null
}
/** gaps carry their session as "6:15 AM - 7:45 AM" */
function gapsOf(r: AttendanceRow) {
	if (!shiftKey.value) return r.gaps ?? []
	const labels = new Set(r.sessions.filter((s) => s.session === shiftKey.value).map((s) => `${time12(s.start)} - ${time12(s.end)}`))
	return (r.gaps ?? []).filter((g) => labels.has(g.session))
}
const SHIFT_ICON = { morning: Sunrise, afternoon: Sun, evening: Sunset } as const
const VERDICT_STATUS = { present: "Present", absent: "Absent", off: "On Leave" } as const
/** the month's rows for the chosen shift (all rows when no shift is chosen) */
const shiftRows = computed(() => (data.value?.rows ?? []).filter((r) => !shiftKey.value || verdictFor(r, shiftKey.value)))
const shiftOptions = computed(() =>
	(Object.keys(SESSION_LABEL) as SessionKey[]).map((k) => ({ key: k, days: (data.value?.rows ?? []).filter((r) => verdictFor(r, k) && verdictFor(r, k) !== "upcoming").length })),
)
const hasSessions = computed(() => (data.value?.rows ?? []).some((r) => r.sessions.length))
function pickShift(k: SessionKey | "") {
	shiftKey.value = shiftKey.value === k ? "" : k
	selected.value = null
	// a session tile's filter belongs to one session: drop it when another is chosen
	if (shiftKey.value && /^(morning|afternoon|evening):/.test(status.value) && !status.value.startsWith(`${shiftKey.value}:`)) status.value = ""
	if (shiftKey.value && status.value === "Partial") status.value = ""
	router.replace({ query: { ...route.query, shift: shiftKey.value || undefined } })
}
/** the Shift-wise attendance tiles, narrowed to the chosen shift */
const sessionTiles = computed(() => (data.value?.session_summary.sessions ?? []).filter((s) => !shiftKey.value || s.session === shiftKey.value))
const shiftLabel = computed(() => (shiftKey.value ? SESSION_LABEL[shiftKey.value] : ""))

const statuses = computed(() =>
	Object.fromEntries(
		shiftRows.value.map((r) => {
			if (!shiftKey.value) return [r.attendance_date, r.status]
			const v = verdictFor(r, shiftKey.value)
			return [r.attendance_date, v && v !== "upcoming" ? VERDICT_STATUS[v] : ""]
		}),
	),
)
const marks = computed(() => Object.fromEntries(shiftRows.value.map((r) => [r.attendance_date, GAP_KINDS.filter((k) => gapsOf(r).some((g) => g.kind === k))])))
const gapMinutes = (r: AttendanceRow, k: GapKind) => gapsOf(r).filter((g) => g.kind === k).reduce((t, g) => t + g.minutes, 0)
const gapTotals = computed(() => Object.fromEntries(GAP_KINDS.map((k) => [k, shiftRows.value.reduce((t, r) => t + gapMinutes(r, k), 0)])) as Record<GapKind, number>)
const gapDays = computed(() => Object.fromEntries(GAP_KINDS.map((k) => [k, shiftRows.value.filter((r) => gapsOf(r).some((g) => g.kind === k)).length])) as Record<GapKind, number>)
/** status filter: an Attendance status, "Partial", "day:<perfect|imperfect|permission>", "gap:<late|early|between>", or "<session>:<present|absent>" */
const DAY_FILTERS = { "day:perfect": "Perfect days", "day:imperfect": "Imperfect days", "day:permission": "Days with permission" } as const
/** perfect / imperfect: for the whole day, or with a shift chosen for that shift alone */
function isPerfect(r: AttendanceRow) {
	return shiftKey.value ? verdictFor(r, shiftKey.value) === "present" && !gapsOf(r).length : r.perfect
}
function isImperfect(r: AttendanceRow) {
	if (!shiftKey.value) return r.imperfect
	const v = verdictFor(r, shiftKey.value)
	return v === "absent" || (v === "present" && gapsOf(r).length > 0)
}
const glance = computed(() => {
	const d = data.value?.day_summary
	if (!d || !shiftKey.value) return d
	const rs = shiftRows.value
	return {
		perfect: rs.filter(isPerfect).length,
		imperfect: rs.filter(isImperfect).length,
		late: gapDays.value.late,
		absent: rs.filter((r) => verdictFor(r, shiftKey.value as SessionKey) === "absent").length,
		half_day: rs.filter((r) => r.status === "Half Day").length,
		permission: rs.filter((r) => r.permission).length,
	}
})

// with a shift chosen, Present / Absent / On Leave mean that shift's verdict
const VERDICT_BY_STATUS = { Present: "present", Absent: "absent", "On Leave": "off" } as const
function matches(r: AttendanceRow, f: string) {
	if (!f) return true
	if (f === "day:perfect") return isPerfect(r)
	if (f === "day:imperfect") return isImperfect(r)
	if (f === "day:permission") return r.permission
	if (f === "Partial") return isPartial(r.sessions)
	if (f.startsWith("gap:")) return gapsOf(r).some((g) => g.kind === f.slice(4))
	if (shiftKey.value && f in VERDICT_BY_STATUS) return verdictFor(r, shiftKey.value) === VERDICT_BY_STATUS[f as keyof typeof VERDICT_BY_STATUS]
	const [key, verdict] = f.split(":")
	if (verdict) {
		const st = new Set(r.sessions.filter((s) => s.session === key).map((s) => s.status))
		return verdict === "present" ? st.has("present") : st.has("absent") && !st.has("present")
	}
	return r.status === f
}
const rows = computed(() => shiftRows.value.filter((r) => matches(r, status.value) && (!selected.value || r.attendance_date === selected.value)))
function toggleStatus(f: string) {
	status.value = status.value === f ? "" : f
	selected.value = null
	if (f) view.value = "list"
}
const statusLabel = computed(() => {
	const f = status.value
	if (f === "Partial") return "Days a shift was missed"
	if (f in DAY_FILTERS) return DAY_FILTERS[f as keyof typeof DAY_FILTERS]
	if (f.startsWith("gap:")) return `${GAP_META[f.slice(4) as GapKind].label} days`
	const [key, verdict] = f.split(":")
	if (verdict) return `${SESSION_LABEL[key as keyof typeof SESSION_LABEL]} ${verdict}`
	return shiftKey.value && f in VERDICT_BY_STATUS ? `${shiftLabel.value} shift: ${f}` : f
})

function logRows(r: AttendanceRow) {
	const out: { key: string; in: string; out: string; duration: string }[] = []
	let cur: { t: string; ms: number } | null = null
	for (const p of r.punches) {
		const ms = parseLocal(p.time)?.getTime() ?? 0
		if (p.log_type === "IN") cur = { t: p.time, ms }
		else if (cur) {
			out.push({ key: p.name, in: formatTime(cur.t), out: formatTime(p.time), duration: clock((ms - cur.ms) / 1000).replace(/ /g, "") })
			cur = null
		}
	}
	if (cur) out.push({ key: `${r.name}-open`, in: formatTime(cur.t), out: "--:--", duration: "--" })
	if (!out.length && r.in_time) out.push({ key: r.name, in: formatTime(r.in_time), out: formatTime(r.out_time), duration: formatHours(r.working_hours) })
	return out
}

const currentShifts = computed(() => (data.value?.shifts ?? []).filter((s) => s.from_date <= data.value!.today))
const upcomingShifts = computed(() => (data.value?.shifts ?? []).filter((s) => s.from_date > data.value!.today))
// a split shift counts only its sessions, not the break between them
const dailyHours = computed(() => minutesLabel(currentShifts.value.reduce((t, s) => t + workedMinutes(s), 0)))
const timelineItems = computed(() => currentShifts.value.map((s) => ({ start: s.start, end: s.end, sessions: s.sessions, label: s.shift_type })))

// ---- HR: change this person's shifts right here (same sheets as the Shift planner)
const plannerEmployee = computed<PlannerEmployee | null>(() =>
	data.value ? { name: data.value.employee, employee_name: data.value.employee_name, designation: data.value.designation, department: data.value.department, image: data.value.image, shifts: data.value.shifts } : null,
)
const editOpen = ref(false)
const editShift = ref<PlannerShift | null>(null)
function openEdit(s: PlannerShift) {
	editShift.value = s
	editOpen.value = true
}
const allocOpen = ref(false)
const shiftTypes = ref<PlannerShiftType[]>([])
const toasts = useToasts()
async function openAllocate() {
	try {
		shiftTypes.value = await call<PlannerShiftType[]>("shifts.get_shift_types")
		allocOpen.value = true
	} catch (e) {
		toasts.error("Could not load shift timings", e instanceof Error ? e.message : String(e))
	}
}

const isSelf = computed(() => !props.employee || props.employee === session.employee?.name)
const title = computed(() => (isSelf.value ? "Attendance" : titleCase(data.value?.employee_name) || "Attendance"))
function photoUrl(checkin: string) {
	return fileUrl("attendance.get_checkin_photo", { checkin })
}
</script>

<template>
	<div>
		<AppBar :title="title" :subtitle="isSelf ? undefined : [titleCase(data?.designation), data?.employee].filter(Boolean).join(' · ')" :back="isSelf ? '/' : '/team'">
			<template v-if="isSelf" #extension><HeaderTabs :tabs="[{ to: '/check-in', label: 'Today' }, { to: '/attendance', label: 'Overview' }]" /></template>
		</AppBar>

		<ErrorState v-if="error" :error="error" :retrying="loading" @retry="reload" />
		<template v-else-if="!data"><div class="flex gap-2.5"><Skeleton v-for="i in 2" :key="i" card :lines="2" class="flex-1" /></div><Skeleton card :lines="7" class="mt-3" /></template>

		<template v-else>
			<div class="no-scrollbar -mx-3 flex gap-2.5 overflow-x-auto px-3 pb-1 lg:mx-0 lg:grid lg:grid-cols-4 lg:overflow-visible lg:px-0" :class="loading ? 'opacity-60' : ''">
				<StatCard label="Present Days" :value="data.summary.present" tone="mint" :icon="CalendarCheck" />
				<StatCard label="Working Hours" :value="`${Math.round(data.summary.total_hours)}h`" tone="blue" :icon="Clock4" />
				<StatCard label="Absent" :value="data.summary.absent" tone="lavender" :icon="CalendarX" />
				<StatCard label="On Leave" :value="data.summary.on_leave" tone="peach" :icon="Plane" />
			</div>

			<!-- allocated shifts -->
			<section class="card mt-3 p-3.5 lg:mt-4" aria-labelledby="shifts-title">
				<div class="mb-2.5 flex items-center justify-between gap-2">
					<h2 id="shifts-title" class="flex items-center gap-2 font-semibold"><CalendarClock class="h-5 w-5 text-brand-500" /> {{ isSelf ? "My shifts" : "Allocated shifts" }}</h2>
					<button v-if="session.isHr" type="button" class="inline-flex items-center gap-1 rounded-xl bg-brand-50 px-3 py-2 text-[13px] font-semibold text-brand-700 hover:bg-brand-100" @click="openAllocate"><Plus class="h-4 w-4" /> Add shift</button>
				</div>
				<template v-if="data.shifts.length">
					<div v-if="currentShifts.length" class="mb-3 rounded-2xl bg-ink-50 p-3">
						<p class="mb-1.5 flex justify-between text-[12px] text-ink-600"><span>Today</span><span class="font-semibold text-ink-800">{{ dailyHours }} a day</span></p>
						<DayTimeline :items="timelineItems" scale height="md" />
					</div>
					<div>
						<ShiftList :shifts="currentShifts" :today="data.today" :editable="session.isHr" @edit="openEdit" />
						<template v-if="upcomingShifts.length">
							<p class="label mt-3">Starting later</p>
							<ShiftList :shifts="upcomingShifts" :today="data.today" :editable="session.isHr" @edit="openEdit" />
						</template>
					</div>
				</template>
				<div v-else class="rounded-xl border border-dashed border-ink-300 p-3 text-[13px] text-ink-600">
					<p class="font-medium text-ink-800">No shift allocated</p>
					<p v-if="data.default_shift" class="mt-0.5">Attendance uses the default shift: <b class="tabular">{{ timeRange(data.default_shift.start, data.default_shift.end) }}</b></p>
				</div>
				<p v-if="session.isHr && data.shifts.length" class="mt-2.5 text-[12px] text-ink-500">Tap <b>Edit</b> to change a timing or dates, or to remove the shift. Past attendance keeps the old timing.</p>
			</section>

			<!-- shift-wise attendance this month: morning present / evening absent ... -->
			<section v-if="data.session_summary.sessions.length" class="card mt-3 p-3.5 lg:mt-4" aria-labelledby="sessions-title">
				<div class="mb-2.5 flex flex-wrap items-center justify-between gap-x-2 gap-y-0.5">
					<h2 id="sessions-title" class="flex items-center gap-2 font-semibold"><Split class="h-5 w-5 text-brand-500" /> Shift-wise attendance</h2>
					<span class="text-[12px] text-ink-500">This month · tap a number to see the days</span>
				</div>
				<div class="grid gap-2" :class="sessionTiles.length > 1 ? 'sm:grid-cols-2 lg:grid-cols-4' : 'sm:grid-cols-2'">
					<div v-for="s in sessionTiles" :key="s.session" class="rounded-2xl bg-ink-50 p-3">
						<p class="text-[13px] font-semibold text-ink-700">{{ s.label }}</p>
						<div class="mt-1.5 flex gap-2">
							<button type="button" class="flex-1 rounded-xl border px-2 py-1.5 text-left" :class="status === `${s.session}:present` ? 'border-emerald-500 bg-emerald-50 ring-1 ring-emerald-500' : 'border-emerald-200 bg-white hover:bg-emerald-50'" :aria-pressed="status === `${s.session}:present`" @click="toggleStatus(`${s.session}:present`)">
								<span class="tabular block text-xl font-semibold text-emerald-700">{{ s.present }}</span><span class="text-[12px] text-ink-600">Present</span>
							</button>
							<button type="button" class="flex-1 rounded-xl border px-2 py-1.5 text-left" :class="status === `${s.session}:absent` ? 'border-red-500 bg-red-50 ring-1 ring-red-500' : 'border-red-200 bg-white hover:bg-red-50'" :aria-pressed="status === `${s.session}:absent`" @click="toggleStatus(`${s.session}:absent`)">
								<span class="tabular block text-xl font-semibold text-red-700">{{ s.absent }}</span><span class="text-[12px] text-ink-600">Absent</span>
							</button>
						</div>
					</div>
					<button v-if="data.session_summary.sessions.length > 1 && !shiftKey" type="button" class="rounded-2xl border p-3 text-left" :class="status === 'Partial' ? 'border-amber-500 bg-amber-50 ring-1 ring-amber-500' : 'border-amber-200 bg-amber-50/50 hover:bg-amber-50'" :aria-pressed="status === 'Partial'" @click="toggleStatus('Partial')">
						<p class="text-[13px] font-semibold text-ink-700">Partial days</p>
						<span class="tabular mt-1.5 block text-xl font-semibold text-amber-700">{{ data.session_summary.partial }}</span>
						<span class="text-[12px] text-ink-600">Came for one shift, missed another</span>
					</button>
				</div>
			</section>

			<!-- late / early exit / in between this month -->
			<section class="card mt-3 p-3.5 lg:mt-4" aria-labelledby="gaps-title">
				<div class="mb-2.5 flex flex-wrap items-center justify-between gap-x-2 gap-y-0.5">
					<h2 id="gaps-title" class="flex items-center gap-2 font-semibold"><Clock4 class="h-5 w-5 text-brand-500" /> Late, early exit &amp; in between</h2>
					<span class="text-[12px] text-ink-500">This month<template v-if="shiftKey"> · {{ shiftLabel }} shift</template> · tap to see the days</span>
				</div>
				<div class="grid grid-cols-3 gap-2">
					<button v-for="k in GAP_KINDS" :key="k" type="button" class="min-w-0 rounded-xl border px-2 py-2 text-left xs:px-2.5" :class="status === `gap:${k}` ? GAP_META[k].tileOn : GAP_META[k].tile" :aria-pressed="status === `gap:${k}`" @click="toggleStatus(`gap:${k}`)">
						<span class="flex items-center gap-1.5 text-[12.5px] font-semibold text-ink-700"><span class="h-2.5 w-2.5 rounded-full" :class="GAP_META[k].dot" />{{ GAP_META[k].label }}</span>
						<span class="tabular mt-1 block text-xl font-semibold" :class="GAP_META[k].num">{{ gapDays[k] }} <span class="text-[12px] font-normal text-ink-600">{{ gapDays[k] === 1 ? "day" : "days" }}</span></span>
						<span class="text-[12px] text-ink-600">{{ formatHours(gapTotals[k] / 60) }} in all</span>
					</button>
				</div>
			</section>

			<div class="-mx-3 mt-3 flex items-center justify-between bg-ink-100 px-3 py-1.5 lg:mx-0 lg:mt-4 lg:rounded-xl">
				<Segmented v-model="view" label="View" :options="[{ value: 'calendar', label: 'Calendar' }, { value: 'list', label: 'List' }]" />
				<IconButton label="Filter by status" :active="showFilter || !!status" @click="showFilter = !showFilter"><ListFilter class="h-5 w-5" /></IconButton>
			</div>
			<div v-if="hasSessions" class="no-scrollbar -mx-3 mt-2 flex items-center gap-2 overflow-x-auto px-3 lg:mx-0 lg:px-0" role="group" aria-label="Filter by shift">
				<span class="shrink-0 text-[12px] font-semibold uppercase tracking-wide text-ink-500">Shift</span>
				<button type="button" class="h-9 shrink-0 rounded-full border px-3 text-[13px]" :class="!shiftKey ? 'border-brand-500 bg-brand-500 text-white' : 'border-ink-200 bg-white text-ink-700'" :aria-pressed="!shiftKey" @click="pickShift('')">All shifts</button>
				<button
					v-for="o in shiftOptions"
					:key="o.key"
					type="button"
					class="inline-flex h-9 shrink-0 items-center gap-1.5 rounded-full border px-3 text-[13px] disabled:opacity-45"
					:class="shiftKey === o.key ? 'border-brand-500 bg-brand-500 text-white' : 'border-ink-200 bg-white text-ink-700'"
					:aria-pressed="shiftKey === o.key"
					:disabled="!o.days && shiftKey !== o.key"
					:title="o.days ? SESSION_HINT[o.key] : `No ${SESSION_LABEL[o.key].toLowerCase()} shift this month`"
					@click="pickShift(o.key)"
				>
					<component :is="SHIFT_ICON[o.key]" class="h-4 w-4" />{{ SESSION_LABEL[o.key] }}<span class="tabular text-[12px] opacity-75">{{ o.days }}</span>
				</button>
			</div>
			<div v-if="showFilter" class="no-scrollbar -mx-3 mt-2 flex gap-2 overflow-x-auto px-3 lg:mx-0 lg:px-0">
				<button v-for="s in ['', 'day:perfect', 'day:imperfect', 'Present', 'Absent', 'Half Day', 'On Leave', 'day:permission', ...GAP_KINDS.map((k) => `gap:${k}`), ...(data.session_summary.sessions.length > 1 && !shiftKey ? ['Partial'] : [])]" :key="s" class="h-9 shrink-0 rounded-full border px-3 text-[13px]" :class="status === s ? 'border-brand-500 bg-brand-500 text-white' : 'border-ink-200 bg-white text-ink-700'" :aria-pressed="status === s" @click="status = s">{{ s === "Partial" ? "Missed a shift" : s === "day:perfect" ? "Perfect" : s === "day:imperfect" ? "Imperfect" : s === "day:permission" ? "Permission" : s.startsWith("gap:") ? GAP_META[s.slice(4) as GapKind].label : s || "All" }}</button>
			</div>

			<!-- perfect vs imperfect days this month, and why -->
			<section class="card mt-3 p-3.5 lg:mt-4" aria-labelledby="days-title">
				<div class="mb-2.5 flex flex-wrap items-center justify-between gap-x-2 gap-y-0.5">
					<h2 id="days-title" class="flex items-center gap-2 font-semibold"><BadgeCheck class="h-5 w-5 text-brand-500" /> Month at a glance</h2>
					<span class="text-[12px] text-ink-500">This month<template v-if="shiftKey"> · {{ shiftLabel }} shift</template> · tap to see the days</span>
				</div>
				<div class="grid grid-cols-2 gap-2">
					<button type="button" class="rounded-2xl border p-3 text-left" :class="status === 'day:perfect' ? 'border-emerald-500 bg-emerald-50 ring-1 ring-emerald-500' : 'border-emerald-200 bg-emerald-50/50 hover:bg-emerald-50'" :aria-pressed="status === 'day:perfect'" @click="toggleStatus('day:perfect')">
						<p class="text-[13px] font-semibold text-ink-700">Perfect days</p>
						<span class="tabular mt-1 block text-2xl font-semibold text-emerald-700">{{ glance!.perfect }}</span>
						<span class="text-[12px] text-ink-600">On time, full shift, no breaks away</span>
					</button>
					<button type="button" class="rounded-2xl border p-3 text-left" :class="status === 'day:imperfect' ? 'border-red-500 bg-red-50 ring-1 ring-red-500' : 'border-red-200 bg-red-50/50 hover:bg-red-50'" :aria-pressed="status === 'day:imperfect'" @click="toggleStatus('day:imperfect')">
						<p class="text-[13px] font-semibold text-ink-700">Imperfect days</p>
						<span class="tabular mt-1 block text-2xl font-semibold text-red-700">{{ glance!.imperfect }}</span>
						<span class="text-[12px] text-ink-600">Late, absent, half day, left early or away</span>
					</button>
				</div>
				<div class="mt-2 grid grid-cols-3 gap-2 lg:grid-cols-4">
					<button type="button" class="min-w-0 rounded-xl border px-2.5 py-2 text-left" :class="status === 'gap:late' ? GAP_META.late.tileOn : GAP_META.late.tile" :aria-pressed="status === 'gap:late'" @click="toggleStatus('gap:late')">
						<span class="tabular block text-xl font-semibold" :class="GAP_META.late.num">{{ glance!.late }}</span><span class="text-[12px] text-ink-600">Late</span>
					</button>
					<button type="button" class="min-w-0 rounded-xl border px-2.5 py-2 text-left" :class="status === 'Absent' ? 'border-red-500 bg-red-50 ring-1 ring-red-500' : 'border-red-200 bg-white hover:bg-red-50'" :aria-pressed="status === 'Absent'" @click="toggleStatus('Absent')">
						<span class="tabular block text-xl font-semibold text-red-700">{{ glance!.absent }}</span><span class="text-[12px] text-ink-600">Absent</span>
					</button>
					<button type="button" class="min-w-0 rounded-xl border px-2.5 py-2 text-left" :class="status === 'day:permission' ? 'border-brand-500 bg-brand-50 ring-1 ring-brand-500' : 'border-brand-200 bg-white hover:bg-brand-50'" :aria-pressed="status === 'day:permission'" @click="toggleStatus('day:permission')">
						<span class="tabular block text-xl font-semibold text-brand-700">{{ glance!.permission }}</span><span class="text-[12px] text-ink-600">Permission</span>
					</button>
					<button v-if="glance!.half_day" type="button" class="col-span-3 min-w-0 rounded-xl border px-2.5 py-2 text-left lg:col-span-1" :class="status === 'Half Day' ? 'border-amber-500 bg-amber-50 ring-1 ring-amber-500' : 'border-amber-200 bg-white hover:bg-amber-50'" :aria-pressed="status === 'Half Day'" @click="toggleStatus('Half Day')">
						<span class="tabular block text-xl font-semibold text-amber-700">{{ glance!.half_day }}</span><span class="text-[12px] text-ink-600">Half day</span>
					</button>
				</div>
			</section>

			<div :class="view === 'calendar' ? 'lg:grid lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] lg:items-start lg:gap-8' : ''">
			<div v-if="view === 'calendar'" class="lg:sticky lg:top-[120px]">
			<h2 class="section-title mb-2 mt-4">Monthly Attendance</h2>
			<AttendanceCalendar v-model:month="month" v-model:selected="selected" :statuses="statuses" :marks="marks" :loading="loading" legend />
			</div>
			<h2 v-else class="section-title mb-2 mt-4">Monthly Attendance</h2>

			<section class="mt-3 space-y-2.5 lg:mt-4" :class="view === 'list' ? 'lg:grid lg:grid-cols-2 lg:gap-3 lg:space-y-0 xl:grid-cols-3' : 'lg:pt-9'">
				<p v-if="status || shiftKey" class="flex items-center justify-between rounded-xl bg-brand-50 px-3 py-2 text-[13px] text-brand-800 lg:col-span-full">
					<span>Showing: <b>{{ status ? statusLabel : `${shiftLabel} shift` }}</b> · {{ rows.length }} {{ rows.length === 1 ? "day" : "days" }}</span>
					<button type="button" class="font-semibold underline" @click="status = ''; if (shiftKey) pickShift('')">Clear</button>
				</p>
				<p v-if="view === 'calendar' && !selected" class="text-center text-[13px] text-ink-500">{{ isDesktop ? "Whole month below · click a day to see just that day" : "Tap a day to see its punches" }}</p>
				<template v-if="view === 'list' || selected || isDesktop">
					<article v-for="r in rows" :key="r.name" class="card overflow-hidden">
						<div class="flex items-center justify-between gap-2 px-3.5 py-2.5">
							<p class="font-medium">{{ formatDate(r.attendance_date, { weekday: true }) }}</p>
							<div class="flex items-center gap-1.5">
								<StatusBadge :status="r.status" />
								<template v-if="!isSelf"><a v-for="p in r.punches.filter((x) => x.has_photo)" :key="p.name" :href="photoUrl(p.name)" target="_blank" rel="noopener" class="grid h-8 w-8 place-items-center rounded-full text-ink-500 hover:bg-ink-50" :aria-label="`Photo for ${formatTime(p.time)} punch`"><Camera class="h-4 w-4" /></a></template>
							</div>
						</div>
						<SessionChips v-if="r.sessions.length" class="px-3.5 pb-2.5" :sessions="r.sessions" :focus="shiftKey" />
						<GapChips v-if="gapsOf(r).length" class="px-3.5 pb-2.5" :gaps="gapsOf(r)" />
						<LogTable v-if="r.status !== 'On Leave' && r.status !== 'Absent'" :rows="logRows(r)" empty="No punches recorded" />
						<p v-else class="border-t border-ink-200 px-3.5 py-2.5 text-[13px] text-ink-500">{{ r.leave_type || r.status }}</p>
					</article>
					<div v-if="!rows.length" class="card lg:col-span-full"><EmptyState :description="selected ? `Nothing recorded on ${formatDate(selected)}.` : 'No attendance recorded for this month.'" /></div>
				</template>
			</section>
			</div>
		</template>

		<template v-if="data && session.isHr && plannerEmployee">
			<EditShiftSheet v-model="editOpen" :employee="plannerEmployee" :shift="editShift" :today="data.today" @saved="reload" />
			<AllocateSheet v-model="allocOpen" :employees="[plannerEmployee]" :shift-types="shiftTypes" :today="data.today" @saved="reload" @deselect="allocOpen = false" />
		</template>
	</div>
</template>
