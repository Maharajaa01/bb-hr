<script setup lang="ts">
import { Info } from "lucide-vue-next"
import { computed, ref, watch } from "vue"

import { ApiError, call } from "@/api/client"
import type { DaySessions, PermissionRequest, PermissionType, ShiftSession } from "@/api/types"
import TimePicker12 from "@/components/shifts/TimePicker12.vue"
import AppButton from "@/components/ui/AppButton.vue"
import Segmented from "@/components/ui/Segmented.vue"
import Sheet from "@/components/ui/Sheet.vue"
import Spinner from "@/components/ui/Spinner.vue"
import { isoDate } from "@/lib/format"
import { minutesLabel, PAY_RULE, PERMISSION_TYPES } from "@/lib/permissions"
import { DAY, span, time12, toMinutes } from "@/lib/shifts"
import { useToasts } from "@/stores/toast"

const open = defineModel<boolean>({ required: true })
const emit = defineEmits<{ created: [PermissionRequest] }>()
const toasts = useToasts()

const kind = ref<PermissionType>("Leave")
const fromDate = ref(isoDate(new Date()))
const toDate = ref(isoDate(new Date()))
const reason = ref("")
const sessionIdx = ref(0)
const fromTime = ref("09:00")
const toTime = ref("09:30")
const saving = ref(false)

const day = ref<DaySessions | null>(null)
const dayLoading = ref(false)
const dayError = ref("")

const isTime = computed(() => kind.value !== "Leave")
/** Leave on a single day can be for one session of a split shift; -1 is the whole day. */
const leaveSessionIdx = ref(-1)
const singleDayLeave = computed(() => kind.value === "Leave" && !!fromDate.value && toDate.value === fromDate.value)
const needsDay = computed(() => isTime.value || singleDayLeave.value)
const leaveSessions = computed(() => (singleDayLeave.value && !day.value?.holiday ? day.value?.sessions ?? [] : []))
const leaveSession = computed<ShiftSession | null>(() => (leaveSessions.value.length > 1 ? leaveSessions.value[leaveSessionIdx.value] ?? null : null))
const session = computed<ShiftSession | null>(() => day.value?.sessions[sessionIdx.value] ?? null)

function hhmm(m: number): string {
	const x = ((m % DAY) + DAY) % DAY
	return `${String(Math.floor(x / 60)).padStart(2, "0")}:${String(x % 60).padStart(2, "0")}`
}

/** Sensible starting times inside the chosen session. */
function resetTimes() {
	const s = session.value
	if (!s) return
	const [a, b] = span(s.start, s.end)
	const mid = Math.min(a + 30, b)
	if (kind.value === "Late Arrival") toTime.value = hhmm(mid)
	else if (kind.value === "Early Exit") fromTime.value = hhmm(Math.max(b - 30, a))
	else {
		fromTime.value = hhmm(a + Math.floor((b - a) / 2 / 5) * 5)
		toTime.value = hhmm(Math.min(toMinutes(fromTime.value) + 30, b))
	}
}

async function loadDay() {
	leaveSessionIdx.value = -1
	if (!needsDay.value || !fromDate.value) {
		day.value = null
		return
	}
	dayLoading.value = true
	dayError.value = ""
	try {
		day.value = await call<DaySessions>("permissions.get_day_sessions", { date: fromDate.value })
		sessionIdx.value = 0
		resetTimes()
	} catch (e) {
		day.value = null
		dayError.value = e instanceof ApiError ? e.message : String(e)
	} finally {
		dayLoading.value = false
	}
}

watch([kind, fromDate, toDate], () => {
	if (toDate.value < fromDate.value) toDate.value = fromDate.value
	void loadDay()
})
watch(sessionIdx, resetTimes)
watch(open, (v) => {
	if (v) {
		reason.value = ""
		void loadDay()
	}
})

/** The window the request covers, in minutes on the session's timeline (overnight aware). */
const window = computed<[number, number] | null>(() => {
	const s = session.value
	if (!s) return null
	const [a, b] = span(s.start, s.end)
	const place = (t: string) => {
		const m = toMinutes(t)
		return m < a && m + DAY <= b ? m + DAY : m
	}
	if (kind.value === "Late Arrival") return [a, place(toTime.value)]
	if (kind.value === "Early Exit") return [place(fromTime.value), b]
	return [place(fromTime.value), place(toTime.value)]
})

const timeProblem = computed(() => {
	const s = session.value
	const w = window.value
	if (!s || !w) return ""
	const [a, b] = span(s.start, s.end)
	if (w[0] < a || w[1] > b) return `Pick a time between ${time12(s.start)} and ${time12(s.end)}.`
	if (w[1] <= w[0]) return kind.value === "In Between" ? "The return time must be after the leaving time." : "Pick a time inside the session."
	return ""
})

const canSubmit = computed(() => {
	if (!reason.value.trim() || saving.value) return false
	if (!isTime.value) return !!fromDate.value && toDate.value >= fromDate.value
	return !!session.value && !timeProblem.value && !day.value?.holiday
})

async function submit() {
	if (!canSubmit.value) return
	saving.value = true
	try {
		const args: Record<string, unknown> = { permission_type: kind.value, from_date: fromDate.value, reason: reason.value.trim() }
		if (kind.value === "Leave") args.to_date = toDate.value
		if (kind.value === "Leave" && leaveSession.value) args.session = leaveSession.value.label
		if (isTime.value && session.value) args.session = session.value.label
		if (kind.value === "Late Arrival") args.to_time = toTime.value
		if (kind.value === "Early Exit") args.from_time = fromTime.value
		if (kind.value === "In Between") Object.assign(args, { from_time: fromTime.value, to_time: toTime.value })
		const row = await call<PermissionRequest>("permissions.create_request", args, { method: "POST" })
		toasts.success("Request sent", "Your manager or HR will approve it.")
		emit("created", row)
		open.value = false
	} catch (e) {
		toasts.error(e instanceof ApiError && e.title ? e.title : "Could not send", e instanceof Error ? e.message : String(e))
	} finally {
		saving.value = false
	}
}

const typeOptions = PERMISSION_TYPES.map((t) => ({ value: t.value, label: t.label }))
const hint = computed(() => PERMISSION_TYPES.find((t) => t.value === kind.value)?.hint)
</script>

<template>
	<Sheet v-model="open" title="New permission request">
		<form class="space-y-4" @submit.prevent="submit">
			<div>
				<Segmented v-model="kind" :options="typeOptions" label="Permission type" class="w-full [&>button]:flex-1" />
				<p class="mt-1.5 text-[13px] text-ink-500">{{ hint }}</p>
			</div>

			<div class="grid grid-cols-1 gap-3" :class="kind === 'Leave' ? 'xs:grid-cols-2' : ''">
				<label><span class="label">{{ kind === "Leave" ? "From" : "Date" }}</span><input v-model="fromDate" type="date" class="field" :min="isoDate(new Date())" required /></label>
				<label v-if="kind === 'Leave'"><span class="label">To</span><input v-model="toDate" type="date" class="field" :min="fromDate" required /></label>
			</div>

			<template v-if="kind === 'Leave'">
				<div v-if="singleDayLeave && dayLoading" class="flex items-center gap-2 text-sm text-ink-500"><Spinner class="h-4 w-4" /> Loading your shift…</div>
				<div v-else-if="leaveSessions.length > 1">
					<span class="label">Which shift?</span>
					<div class="flex flex-wrap gap-2" role="radiogroup" aria-label="Which shift">
						<button
							type="button"
							role="radio"
							:aria-checked="leaveSessionIdx === -1"
							class="rounded-xl border px-3 py-2 text-sm font-medium"
							:class="leaveSessionIdx === -1 ? 'border-brand-500 bg-brand-50 text-brand-700' : 'border-ink-200 bg-white text-ink-700'"
							@click="leaveSessionIdx = -1"
						>
							Whole day
						</button>
						<button
							v-for="(s, i) in leaveSessions"
							:key="s.label"
							type="button"
							role="radio"
							:aria-checked="leaveSessionIdx === i"
							class="rounded-xl border px-3 py-2 text-sm font-medium"
							:class="leaveSessionIdx === i ? 'border-brand-500 bg-brand-50 text-brand-700' : 'border-ink-200 bg-white text-ink-700'"
							@click="leaveSessionIdx = i"
						>
							{{ time12(s.start) }} – {{ time12(s.end) }}
						</button>
					</div>
					<p class="mt-1.5 text-[13px] text-ink-500">
						<template v-if="leaveSession">Only this shift is taken off · <strong>{{ minutesLabel(leaveSession.minutes) }}</strong>. Come in for your other shifts that day.</template>
						<template v-else>All your shifts that day are taken off.</template>
					</p>
				</div>
				<p v-else-if="!singleDayLeave && fromDate" class="text-[13px] text-ink-500">To take only one shift off, pick the same From and To date.</p>
			</template>

			<template v-if="isTime">
				<div v-if="dayLoading" class="flex items-center gap-2 text-sm text-ink-500"><Spinner class="h-4 w-4" /> Loading your shift…</div>
				<p v-else-if="dayError" class="rounded-xl bg-danger-soft p-3 text-sm text-danger">{{ dayError }}</p>
				<p v-else-if="day?.holiday" class="rounded-xl bg-sky-50 p-3 text-sm text-sky-800">This day is a holiday ({{ day.holiday }}). No permission needed.</p>
				<p v-else-if="day && !day.sessions.length" class="rounded-xl bg-ink-50 p-3 text-sm text-ink-600">You have no shift on this day.</p>
				<template v-else-if="day">
					<div>
						<span class="label">Which shift?</span>
						<div class="flex flex-wrap gap-2" role="radiogroup" aria-label="Shift session">
							<button
								v-for="(s, i) in day.sessions"
								:key="s.label"
								type="button"
								role="radio"
								:aria-checked="sessionIdx === i"
								class="rounded-xl border px-3 py-2 text-sm font-medium"
								:class="sessionIdx === i ? 'border-brand-500 bg-brand-50 text-brand-700' : 'border-ink-200 bg-white text-ink-700'"
								@click="sessionIdx = i"
							>
								{{ time12(s.start) }} – {{ time12(s.end) }}
							</button>
						</div>
					</div>
					<TimePicker12 v-if="kind === 'Late Arrival'" v-model="toTime" label="I will arrive at" />
					<TimePicker12 v-if="kind === 'Early Exit'" v-model="fromTime" label="I will leave at" />
					<template v-if="kind === 'In Between'">
						<TimePicker12 v-model="fromTime" label="I will step out at" />
						<TimePicker12 v-model="toTime" label="I will be back at" />
					</template>
					<p v-if="timeProblem" class="text-sm text-danger">{{ timeProblem }}</p>
					<p v-else-if="window" class="text-sm text-ink-600">
						Covers {{ time12(hhmm(window[0])) }} – {{ time12(hhmm(window[1])) }} · <strong>{{ minutesLabel(window[1] - window[0]) }}</strong>
					</p>
				</template>
			</template>

			<label class="block"><span class="label">Reason</span><textarea v-model="reason" rows="3" class="field" maxlength="500" placeholder="e.g. Hospital visit" required /></label>

			<p class="flex gap-2 rounded-xl bg-amber-50 p-3 text-[13px] text-amber-900"><Info class="mt-0.5 h-4 w-4 shrink-0" />{{ PAY_RULE }}</p>

			<AppButton type="submit" block :loading="saving" :disabled="!canSubmit">Send request</AppButton>
		</form>
	</Sheet>
</template>
