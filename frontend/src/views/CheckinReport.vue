<script setup lang="ts">
import { CalendarOff, CheckCircle2, Clock, Fingerprint, PenLine, Plus, Search, Smartphone, Undo2, UserX } from "lucide-vue-next"
import { computed, ref, watch } from "vue"

import { ApiError, call } from "@/api/client"
import type { CheckinSource, ManualCheckinResult, SessionKey, SessionReport, SessionReportPerson } from "@/api/types"
import TimePicker12 from "@/components/shifts/TimePicker12.vue"
import AppBar from "@/components/ui/AppBar.vue"
import AppButton from "@/components/ui/AppButton.vue"
import Avatar from "@/components/ui/Avatar.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import Segmented from "@/components/ui/Segmented.vue"
import Sheet from "@/components/ui/Sheet.vue"
import Skeleton from "@/components/ui/Skeleton.vue"
import { useResource } from "@/composables/useResource"
import { formatDate, formatTime, isoDate, titleCase } from "@/lib/format"
import { SESSION_HINT } from "@/lib/sessions"
import { timeRange } from "@/lib/shifts"
import { useToasts } from "@/stores/toast"

type Bucket = "not_checked_in" | "checked_in" | "upcoming" | "no_class" | "off"
const BUCKETS: { value: Bucket; label: string }[] = [
	{ value: "not_checked_in", label: "Not checked in" },
	{ value: "checked_in", label: "Checked in" },
	{ value: "upcoming", label: "Yet to start" },
	{ value: "no_class", label: "No class" },
	{ value: "off", label: "Off" },
]

const toasts = useToasts()
const todayIso = isoDate(new Date())
const date = ref(todayIso)
const session = ref<SessionKey>(currentSession())
const bucket = ref<Bucket>("not_checked_in")
const search = ref("")
const source = ref<CheckinSource | "">("")

const SOURCES: { value: CheckinSource; label: string; icon: typeof Smartphone; chip: string }[] = [
	{ value: "Mobile", label: "Mobile", icon: Smartphone, chip: "bg-brand-50 text-brand-700 border-brand-200" },
	{ value: "Biometric", label: "Biometric", icon: Fingerprint, chip: "bg-violet-50 text-violet-700 border-violet-200" },
	{ value: "Manual", label: "Manual (HR)", icon: PenLine, chip: "bg-amber-50 text-amber-800 border-amber-200" },
]
const SOURCE_BY = Object.fromEntries(SOURCES.map((s) => [s.value, s])) as Record<CheckinSource, (typeof SOURCES)[number]>
watch(bucket, (b) => {
	if (b !== "checked_in") source.value = ""
})

/** same split as api/team.py session_of: before 12 PM morning, 12-4 PM afternoon, later evening */
function currentSession(): SessionKey {
	const h = new Date().getHours()
	return h < 12 ? "morning" : h < 16 ? "afternoon" : "evening"
}

const { data, error, loading, reload } = useResource((signal) => call<SessionReport>("checkin_report.get_session_report", { date: date.value }, { signal }))
watch(date, () => reload())

// keep the chosen session if the day has it, else the first one that does
watch(data, (d) => {
	if (d?.sessions.length && !d.sessions.some((s) => s.session === session.value)) session.value = d.sessions[0].session
})

const group = computed(() => data.value?.sessions.find((s) => s.session === session.value) ?? null)
/** Tab text in plain words: "7 missing", "All in", "Not started", "No class" or "Off" (never a bare x/y). */
function sessionStatus(s: SessionReport["sessions"][number]) {
	const missing = s.not_checked_in.length
	if (missing) return `${missing} missing`
	if (s.checked_in.length) return "All in"
	if (s.upcoming.length) return "Not started"
	return s.no_class?.length ? "No class" : "Off"
}
const sessionOptions = computed(() => (data.value?.sessions ?? []).map((s) => ({ value: s.session, label: `${s.label} · ${sessionStatus(s)}` })))

/** One sentence under the tabs, e.g. "12 of 19 checked in · 7 not yet · 3 shifts not started · 2 off". */
const sessionSummary = computed(() => {
	const g = group.value
	if (!g) return ""
	const inn = g.checked_in.length
	const expected = inn + g.not_checked_in.length
	const parts: string[] = []
	if (expected) parts.push(`${inn} of ${expected} checked in`, g.not_checked_in.length ? `${g.not_checked_in.length} not yet` : "everyone is in")
	if (g.upcoming.length) parts.push(`${g.upcoming.length} ${g.upcoming.length === 1 ? "shift has" : "shifts have"} not started yet`)
	if (g.no_class?.length) parts.push(`${g.no_class.length} no class`)
	if (g.off.length) parts.push(`${g.off.length} off`)
	return parts.join(" · ")
})
const people = computed(() => {
	const q = search.value.trim().toLowerCase()
	return (group.value?.[bucket.value] ?? []).filter(
		(p) => (!q || p.employee_name.toLowerCase().includes(q) || p.employee.toLowerCase().includes(q)) && (!source.value || p.source === source.value),
	)
})

function shiftsLabel(p: SessionReportPerson) {
	return p.shifts.map((s) => timeRange(s.start, s.end)).join(", ")
}
function offLabel(p: SessionReportPerson) {
	if (p.holiday !== null && p.holiday !== undefined) return p.holiday || "Holiday"
	return p.leave_type ? `On leave · ${p.leave_type}` : p.day_status
}

// ---- No Class (HR Manager): HR told the teacher there is no class this session
const noClassOpen = ref(false)
const noClassTarget = ref<SessionReportPerson | null>(null)
const noClassReason = ref("")
const noClassSaving = ref(false)
const undoing = ref<string | null>(null)

function openNoClass(p: SessionReportPerson) {
	noClassTarget.value = p
	noClassReason.value = ""
	noClassOpen.value = true
}

async function saveNoClass() {
	if (!noClassTarget.value) return
	noClassSaving.value = true
	try {
		const r = await call<{ message: string }>(
			"checkin_report.mark_no_class",
			{ employee: noClassTarget.value.employee, date: date.value, session: session.value, reason: noClassReason.value.trim() },
			{ method: "POST" },
		)
		noClassOpen.value = false
		toasts.success(r.message)
		await reload()
	} catch (e) {
		toasts.error(e instanceof ApiError && e.title ? e.title : "Could not mark No class", e instanceof Error ? e.message : String(e))
	} finally {
		noClassSaving.value = false
	}
}

async function undoNoClass(p: SessionReportPerson) {
	undoing.value = p.employee
	try {
		const r = await call<{ message: string }>("checkin_report.clear_no_class", { employee: p.employee, date: date.value, session: session.value }, { method: "POST" })
		toasts.success(r.message)
		await reload()
	} catch (e) {
		toasts.error(e instanceof ApiError && e.title ? e.title : "Could not undo No class", e instanceof Error ? e.message : String(e))
	} finally {
		undoing.value = null
	}
}

// ---- manual check-in (HR Manager)
const sheetOpen = ref(false)
const target = ref<SessionReportPerson | null>(null)
const inTime = ref("09:00")
const withOut = ref(false)
const outTime = ref("10:00")
const reason = ref("")
const saving = ref(false)

function openManual(p: SessionReportPerson) {
	target.value = p
	inTime.value = p.shifts[0]?.start ?? "09:00"
	outTime.value = p.shifts[p.shifts.length - 1]?.end ?? "10:00"
	withOut.value = date.value !== todayIso
	reason.value = ""
	sheetOpen.value = true
}

async function saveManual() {
	if (!target.value) return
	saving.value = true
	try {
		const r = await call<ManualCheckinResult>(
			"checkin_report.create_manual_checkin",
			{ employee: target.value.employee, date: date.value, in_time: inTime.value, out_time: withOut.value ? outTime.value : null, reason: reason.value.trim() },
			{ method: "POST" },
		)
		sheetOpen.value = false
		if (r.warning) toasts.warning(r.message, r.warning)
		else toasts.success(r.message)
		await reload()
	} catch (e) {
		toasts.error(e instanceof ApiError && e.title ? e.title : "Could not add check-in", e instanceof Error ? e.message : String(e))
	} finally {
		saving.value = false
	}
}
</script>

<template>
	<div>
		<AppBar title="Check-in report" :subtitle="formatDate(date, { weekday: true })" />

		<div class="mb-3 flex flex-wrap items-end gap-2">
			<label><span class="label">Date</span><input v-model="date" type="date" class="field !py-2" :max="todayIso" required /></label>
			<label class="relative min-w-[10rem] flex-1">
				<span class="label">Search</span>
				<Search class="pointer-events-none absolute bottom-2.5 left-3 h-4 w-4 text-ink-400" />
				<input v-model="search" type="search" class="field !py-2 !pl-9" placeholder="Name or ID" />
			</label>
		</div>

		<ErrorState v-if="error" :error="error" :retrying="loading" @retry="reload" />
		<Skeleton v-else-if="!data" card :lines="8" />
		<template v-else>
			<div v-if="!data.sessions.length" class="card">
				<EmptyState :icon="Clock" title="No shifts on this day" description="Nobody has a shift assigned for this date." />
			</div>
			<template v-else>
				<Segmented v-model="session" :options="sessionOptions" label="Session" stack class="mb-1" />
				<p class="text-sm font-medium text-ink-800">{{ sessionSummary }}</p>
				<p class="mb-3 text-[12px] text-ink-500">{{ SESSION_HINT[session] }}</p>

				<div class="mb-3 flex flex-wrap gap-2" role="group" aria-label="Filter">
					<button
						v-for="b in BUCKETS"
						:key="b.value"
						class="rounded-full border px-3 py-1.5 text-sm font-medium"
						:class="bucket === b.value ? (b.value === 'not_checked_in' ? 'border-danger bg-danger text-white' : 'border-brand-600 bg-brand-600 text-white') : 'border-ink-200 bg-white text-ink-700'"
						:aria-pressed="bucket === b.value"
						@click="bucket = b.value"
					>
						{{ b.label }} · {{ group?.[b.value]?.length ?? 0 }}
					</button>
				</div>

				<div v-if="bucket === 'checked_in' && group" class="mb-3 flex flex-wrap gap-2" role="group" aria-label="Filter by check-in source">
					<button
						v-for="s in SOURCES"
						:key="s.value"
						class="inline-flex items-center gap-1.5 rounded-xl border px-2.5 py-1.5 text-[13px] font-medium"
						:class="source === s.value ? 'border-ink-800 bg-ink-800 text-white' : s.chip"
						:aria-pressed="source === s.value"
						@click="source = source === s.value ? '' : s.value"
					>
						<component :is="s.icon" class="h-4 w-4" />{{ s.label }} · {{ group.by_source[s.value] }}
					</button>
				</div>

				<div class="card divide-y divide-brand-50" :class="loading ? 'opacity-60' : ''">
					<div v-for="p in people" :key="p.employee" class="flex items-center gap-3 px-4 py-3">
						<Avatar :name="p.employee_name" :image="p.image" />
						<div class="min-w-0 flex-1">
							<RouterLink :to="`/team/${p.employee}`" class="block truncate font-semibold hover:underline">{{ titleCase(p.employee_name) }}</RouterLink>
							<p class="truncate text-sm text-ink-500">{{ p.designation || p.employee }} · {{ shiftsLabel(p) }}</p>
							<p v-if="bucket === 'checked_in'" class="flex flex-wrap items-center gap-x-2 gap-y-1 text-[13px] font-medium text-emerald-700">
								{{ p.first_in ? `In at ${formatTime(p.first_in)}` : "In since an earlier session" }}
								<span v-if="p.source" class="inline-flex items-center gap-1 rounded-md border px-1.5 py-0.5 text-[11px] font-semibold" :class="SOURCE_BY[p.source].chip">
									<component :is="SOURCE_BY[p.source].icon" class="h-3 w-3" />{{ SOURCE_BY[p.source].label }}
								</span>
							</p>
							<p v-else-if="bucket === 'off'" class="truncate text-[13px] text-sky-800">{{ offLabel(p) }}</p>
							<p v-else-if="bucket === 'no_class'" class="text-[13px] text-violet-800">
								Unpaid, no penalty<template v-if="p.no_class?.reason"> · {{ p.no_class.reason }}</template><template v-if="p.no_class?.marked_by"> · by {{ p.no_class.marked_by }}</template>
							</p>
						</div>
						<div v-if="data.can_mark && (bucket === 'not_checked_in' || bucket === 'upcoming')" class="flex shrink-0 flex-col gap-1.5 sm:flex-row">
							<AppButton v-if="bucket === 'not_checked_in'" size="sm" variant="secondary" @click="openManual(p)"><Plus class="h-4 w-4" />Check in</AppButton>
							<AppButton size="sm" variant="secondary" @click="openNoClass(p)"><CalendarOff class="h-4 w-4" />No class</AppButton>
						</div>
						<AppButton v-else-if="data.can_mark && bucket === 'no_class'" size="sm" variant="secondary" :loading="undoing === p.employee" @click="undoNoClass(p)"><Undo2 class="h-4 w-4" />Undo</AppButton>
						<UserX v-else-if="bucket === 'not_checked_in'" class="h-5 w-5 shrink-0 text-danger" aria-label="Not checked in" />
						<CheckCircle2 v-else-if="bucket === 'checked_in'" class="h-5 w-5 shrink-0 text-emerald-600" aria-label="Checked in" />
						<CalendarOff v-else-if="bucket === 'no_class'" class="h-5 w-5 shrink-0 text-violet-600" aria-label="No class" />
					</div>
					<EmptyState
						v-if="!people.length"
						:icon="bucket === 'not_checked_in' ? CheckCircle2 : Clock"
						:title="search ? 'No match' : bucket === 'not_checked_in' ? 'Everyone has checked in' : 'Nobody here'"
					/>
				</div>
				<p v-if="data.no_shift" class="mt-3 text-[13px] text-ink-500">{{ data.no_shift }} active employee{{ data.no_shift === 1 ? " has" : "s have" }} no shift on this day and {{ data.no_shift === 1 ? "is" : "are" }} not listed.</p>
			</template>
		</template>

		<Sheet v-model="noClassOpen" title="Mark No class">
			<form v-if="noClassTarget" class="space-y-4" @submit.prevent="saveNoClass">
				<p class="break-words text-[14px] text-ink-700">
					<strong>{{ titleCase(noClassTarget.employee_name) }}</strong> · {{ formatDate(date, { weekday: true }) }}<br />
					<span class="text-ink-500">{{ group?.label }} session · {{ shiftsLabel(noClassTarget) }}</span>
				</p>
				<div class="rounded-xl border border-violet-200 bg-violet-50 p-3 text-[13px] text-violet-900">
					Use this when you have told the teacher there is no class at this time.
					<ul class="mt-1.5 list-disc space-y-0.5 pl-5">
						<li>This session is <strong>not paid</strong>.</li>
						<li>There is <strong>no penalty</strong>: no absent or late cut for it.</li>
						<li>Their other sessions today are checked as usual.</li>
					</ul>
				</div>
				<label class="block"><span class="label">Reason (optional)</span><textarea v-model="noClassReason" rows="3" class="field" maxlength="500" placeholder="e.g. No students for the 6 PM batch, informed by phone" /></label>
				<AppButton type="submit" block :loading="noClassSaving">Mark No class</AppButton>
			</form>
		</Sheet>

		<Sheet v-model="sheetOpen" title="Add check-in manually">
			<form v-if="target" class="space-y-4" @submit.prevent="saveManual">
				<p class="break-words text-[14px] text-ink-700">
					<strong>{{ titleCase(target.employee_name) }}</strong> · {{ formatDate(date, { weekday: true }) }}<br />
					<span class="text-ink-500">Shift {{ shiftsLabel(target) }}</span>
				</p>
				<TimePicker12 v-model="inTime" label="Check-in time" />
				<label class="flex min-h-11 cursor-pointer items-center gap-3 text-[15px]"><input v-model="withOut" type="checkbox" class="h-5 w-5 shrink-0 accent-brand-500" />Also add check-out</label>
				<TimePicker12 v-if="withOut" v-model="outTime" label="Check-out time" />
				<label class="block"><span class="label">Reason (optional)</span><textarea v-model="reason" rows="3" class="field" maxlength="500" placeholder="e.g. Forgot to punch, phone not working" /></label>
				<p class="text-[13px] text-ink-500">The punch is saved as a manual entry with your name, and the day's attendance is updated.</p>
				<AppButton type="submit" block :loading="saving">Save check-in</AppButton>
			</form>
		</Sheet>
	</div>
</template>
