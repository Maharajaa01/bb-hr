<script setup lang="ts">
import { CalendarCheck, CalendarClock, CalendarX, Camera, Clock4, ListFilter, Plane, Plus, Split } from "lucide-vue-next"
import { useMediaQuery } from "@vueuse/core"
import { computed, ref, watch } from "vue"
import { useRoute, useRouter } from "vue-router"

import { call, fileUrl } from "@/api/client"
import type { AttendanceHistory, AttendanceRow, GapKind, PlannerEmployee, PlannerShift, PlannerShiftType } from "@/api/types"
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
import { SESSION_LABEL, isPartial } from "@/lib/sessions"
import { span, timeRange } from "@/lib/shifts"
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

const statuses = computed(() => Object.fromEntries((data.value?.rows ?? []).map((r) => [r.attendance_date, r.status])))
const marks = computed(() => Object.fromEntries((data.value?.rows ?? []).map((r) => [r.attendance_date, GAP_KINDS.filter((k) => r.gaps?.some((g) => g.kind === k))])))
const gapMinutes = (r: AttendanceRow, k: GapKind) => (r.gaps ?? []).filter((g) => g.kind === k).reduce((t, g) => t + g.minutes, 0)
const gapTotals = computed(() => Object.fromEntries(GAP_KINDS.map((k) => [k, (data.value?.rows ?? []).reduce((t, r) => t + gapMinutes(r, k), 0)])) as Record<GapKind, number>)
/** status filter: an Attendance status, "Partial", "gap:<late|early|between>", or "<session>:<present|absent>" */
function matches(r: AttendanceRow, f: string) {
	if (!f) return true
	if (f === "Partial") return isPartial(r.sessions)
	if (f.startsWith("gap:")) return (r.gaps ?? []).some((g) => g.kind === f.slice(4))
	const [key, verdict] = f.split(":")
	if (verdict) {
		const st = new Set(r.sessions.filter((s) => s.session === key).map((s) => s.status))
		return verdict === "present" ? st.has("present") : st.has("absent") && !st.has("present")
	}
	return r.status === f
}
const rows = computed(() => (data.value?.rows ?? []).filter((r) => matches(r, status.value) && (!selected.value || r.attendance_date === selected.value)))
function toggleStatus(f: string) {
	status.value = status.value === f ? "" : f
	selected.value = null
	if (f) view.value = "list"
}
const statusLabel = computed(() => {
	const f = status.value
	if (f === "Partial") return "Days a shift was missed"
	if (f.startsWith("gap:")) return `${GAP_META[f.slice(4) as GapKind].label} days`
	const [key, verdict] = f.split(":")
	return verdict ? `${SESSION_LABEL[key as keyof typeof SESSION_LABEL]} ${verdict}` : f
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
const dailyHours = computed(() => {
	const mins = currentShifts.value.reduce((t, s) => t + (span(s.start, s.end)[1] - span(s.start, s.end)[0]), 0)
	return [Math.floor(mins / 60) ? `${Math.floor(mins / 60)} h` : "", mins % 60 ? `${mins % 60} m` : ""].filter(Boolean).join(" ") || "0 m"
})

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
						<DayTimeline :items="currentShifts.map((s) => ({ start: s.start, end: s.end, label: s.shift_type }))" scale height="md" />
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
				<div class="mb-2.5 flex items-center justify-between gap-2">
					<h2 id="sessions-title" class="flex items-center gap-2 font-semibold"><Split class="h-5 w-5 text-brand-500" /> Shift-wise attendance</h2>
					<span class="text-[12px] text-ink-500">This month · tap a number to see the days</span>
				</div>
				<div class="grid gap-2" :class="data.session_summary.sessions.length > 1 ? 'sm:grid-cols-2 lg:grid-cols-4' : 'sm:grid-cols-2'">
					<div v-for="s in data.session_summary.sessions" :key="s.session" class="rounded-2xl bg-ink-50 p-3">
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
					<button v-if="data.session_summary.sessions.length > 1" type="button" class="rounded-2xl border p-3 text-left" :class="status === 'Partial' ? 'border-amber-500 bg-amber-50 ring-1 ring-amber-500' : 'border-amber-200 bg-amber-50/50 hover:bg-amber-50'" :aria-pressed="status === 'Partial'" @click="toggleStatus('Partial')">
						<p class="text-[13px] font-semibold text-ink-700">Partial days</p>
						<span class="tabular mt-1.5 block text-xl font-semibold text-amber-700">{{ data.session_summary.partial }}</span>
						<span class="text-[12px] text-ink-600">Came for one shift, missed another</span>
					</button>
				</div>
			</section>

			<!-- late / early exit / in between this month -->
			<section class="card mt-3 p-3.5 lg:mt-4" aria-labelledby="gaps-title">
				<div class="mb-2.5 flex items-center justify-between gap-2">
					<h2 id="gaps-title" class="flex items-center gap-2 font-semibold"><Clock4 class="h-5 w-5 text-brand-500" /> Late, early exit &amp; in between</h2>
					<span class="text-[12px] text-ink-500">This month · tap to see the days</span>
				</div>
				<div class="grid grid-cols-3 gap-2">
					<button v-for="k in GAP_KINDS" :key="k" type="button" class="rounded-xl border px-2.5 py-2 text-left" :class="status === `gap:${k}` ? GAP_META[k].tileOn : GAP_META[k].tile" :aria-pressed="status === `gap:${k}`" @click="toggleStatus(`gap:${k}`)">
						<span class="flex items-center gap-1.5 text-[12.5px] font-semibold text-ink-700"><span class="h-2.5 w-2.5 rounded-full" :class="GAP_META[k].dot" />{{ GAP_META[k].label }}</span>
						<span class="tabular mt-1 block text-xl font-semibold" :class="GAP_META[k].num">{{ data.gap_summary?.[k] ?? 0 }} <span class="text-[12px] font-normal text-ink-600">{{ (data.gap_summary?.[k] ?? 0) === 1 ? "day" : "days" }}</span></span>
						<span class="text-[12px] text-ink-600">{{ formatHours(gapTotals[k] / 60) }} in all</span>
					</button>
				</div>
			</section>

			<div class="-mx-3 mt-3 flex items-center justify-between bg-ink-100 px-3 py-1.5 lg:mx-0 lg:mt-4 lg:rounded-xl">
				<Segmented v-model="view" label="View" :options="[{ value: 'calendar', label: 'Calendar' }, { value: 'list', label: 'List' }]" />
				<IconButton label="Filter by status" :active="showFilter || !!status" @click="showFilter = !showFilter"><ListFilter class="h-5 w-5" /></IconButton>
			</div>
			<div v-if="showFilter" class="no-scrollbar -mx-3 mt-2 flex gap-2 overflow-x-auto px-3 lg:mx-0 lg:px-0">
				<button v-for="s in ['', 'Present', 'Absent', 'Half Day', 'On Leave', ...GAP_KINDS.map((k) => `gap:${k}`), ...(data.session_summary.sessions.length > 1 ? ['Partial'] : [])]" :key="s" class="h-9 shrink-0 rounded-full border px-3 text-[13px]" :class="status === s ? 'border-brand-500 bg-brand-500 text-white' : 'border-ink-200 bg-white text-ink-700'" :aria-pressed="status === s" @click="status = s">{{ s === "Partial" ? "Missed a shift" : s.startsWith("gap:") ? GAP_META[s.slice(4) as GapKind].label : s || "All" }}</button>
			</div>

			<div :class="view === 'calendar' ? 'lg:grid lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] lg:items-start lg:gap-8' : ''">
			<div v-if="view === 'calendar'" class="lg:sticky lg:top-[120px]">
			<h2 class="section-title mb-2 mt-4">Monthly Attendance</h2>
			<AttendanceCalendar v-model:month="month" v-model:selected="selected" :statuses="statuses" :marks="marks" :loading="loading" legend />
			</div>
			<h2 v-else class="section-title mb-2 mt-4">Monthly Attendance</h2>

			<section class="mt-3 space-y-2.5 lg:mt-4" :class="view === 'list' ? 'lg:grid lg:grid-cols-2 lg:gap-3 lg:space-y-0 xl:grid-cols-3' : 'lg:pt-9'">
				<p v-if="status" class="flex items-center justify-between rounded-xl bg-brand-50 px-3 py-2 text-[13px] text-brand-800 lg:col-span-full">
					<span>Showing: <b>{{ statusLabel }}</b> · {{ rows.length }} {{ rows.length === 1 ? "day" : "days" }}</span>
					<button type="button" class="font-semibold underline" @click="status = ''">Clear</button>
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
						<SessionChips v-if="r.sessions.length" class="px-3.5 pb-2.5" :sessions="r.sessions" />
						<GapChips v-if="r.gaps?.length" class="px-3.5 pb-2.5" :gaps="r.gaps" />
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
