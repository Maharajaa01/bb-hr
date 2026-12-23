<script setup lang="ts">
import { ChevronLeft, ChevronRight } from "lucide-vue-next"
import { computed, ref, watch } from "vue"

import { call } from "@/api/client"
import type { GapKind, HolidayCalendar } from "@/api/types"
import { formatDate, isoDate, MONTH_NAMES } from "@/lib/format"
import { GAP_KINDS, GAP_META } from "@/lib/gaps"
import { holidayIcon, type HolidayIcon } from "@/lib/holidays"

/** Month grid with tinted day tiles: present green, absent red, leave orange, half day split. */
/** `marks`: late / early exit / in-between per day, shown as coloured dots under the date */
/** `employee`: whose holidays to show (festival icons on holiday tiles); defaults to the caller */
const props = defineProps<{ statuses: Record<string, string>; marks?: Record<string, GapKind[]>; loading?: boolean; legend?: boolean; employee?: string }>()
const month = defineModel<string>("month", { required: true }) // "YYYY-MM"
const selected = defineModel<string | null>("selected", { default: null })

const todayIso = isoDate(new Date())
const parts = computed(() => month.value.split("-").map(Number))
const title = computed(() => `${MONTH_NAMES[parts.value[1] - 1]} ${parts.value[0]}`)

const cells = computed(() => {
	const [y, m] = parts.value
	const lead = new Date(y, m - 1, 1).getDay()
	const days = new Date(y, m, 0).getDate()
	const out: ({ date: string; day: number } | null)[] = Array(lead).fill(null)
	for (let d = 1; d <= days; d++) out.push({ date: isoDate(new Date(y, m - 1, d)), day: d })
	return out
})

interface DayHoliday extends HolidayIcon {
	description: string
	/** only this session is off (e.g. "Morning"); the rest of the day is worked */
	session?: string
}
/** holidays by year, fetched once per year shown; weekly offs are left out */
const holidayYears = ref<Record<number, Record<string, DayHoliday>>>({})
async function loadHolidays(year: number) {
	if (holidayYears.value[year]) return
	try {
		const cal = await call<HolidayCalendar>("holidays.get_holidays", { year, employee: props.employee })
		const days: Record<string, DayHoliday> = {}
		for (const h of cal.holidays) if (!h.weekly_off) days[h.date] = { ...holidayIcon(h.description), description: h.description }
		for (const h of cal.session_holidays ?? []) days[h.date] ??= { ...holidayIcon(h.description), description: h.description, session: h.session }
		holidayYears.value = { ...holidayYears.value, [year]: days }
	} catch {
		// the calendar works without holidays
	}
}
watch(() => parts.value[0], (y) => void loadHolidays(y), { immediate: true })
watch(() => props.employee, () => {
	holidayYears.value = {}
	void loadHolidays(parts.value[0])
})
const holidays = computed(() => holidayYears.value[parts.value[0]] ?? {})
const monthHolidays = computed(() => {
	const prefix = month.value + "-"
	return Object.entries(holidays.value)
		.filter(([d]) => d.startsWith(prefix))
		.sort(([a], [b]) => a.localeCompare(b))
		.map(([date, h]) => ({ date, ...h }))
})
function holidayLabel(h: DayHoliday) {
	return h.session ? `${h.description} (${h.session.toLowerCase()} off)` : h.description
}

function shift(delta: number) {
	const [y, m] = parts.value
	const d = new Date(y, m - 1 + delta, 1)
	month.value = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`
	selected.value = null
}

function tone(date: string) {
	const s = props.statuses[date]
	switch (s) {
		case "Present":
		case "Work From Home":
			return "bg-success-soft text-ink-900"
		case "Absent":
			return "bg-danger-soft text-ink-900"
		case "On Leave":
			return "bg-warning-soft text-ink-900"
		case "No Class":
			return "bg-violet-100 text-ink-900"
		case "Half Day":
			return "bg-gradient-to-br from-success-soft from-50% to-white to-50% text-ink-900 ring-1 ring-inset ring-success-soft"
		default: {
			const h = holidays.value[date]
			if (h?.session) return "bg-gradient-to-br from-amber-100 from-50% to-white to-50% text-ink-900 ring-1 ring-inset ring-amber-200"
			if (h) return "bg-amber-100 text-ink-900 ring-1 ring-inset ring-amber-200"
			return "text-ink-900"
		}
	}
}
</script>

<template>
	<section class="card p-2.5 sm:p-3" :class="loading ? 'opacity-60' : ''">
		<div class="mb-2 flex items-center justify-between">
			<button class="grid h-11 w-11 place-items-center rounded-full hover:bg-ink-50" aria-label="Previous month" @click="shift(-1)"><ChevronLeft class="h-5 w-5" /></button>
			<h3 class="text-[18px] font-semibold" aria-live="polite">{{ title }}</h3>
			<button class="grid h-11 w-11 place-items-center rounded-full hover:bg-ink-50" aria-label="Next month" @click="shift(1)"><ChevronRight class="h-5 w-5" /></button>
		</div>
		<div class="grid grid-cols-7 text-center text-[13px] text-ink-700">
			<span v-for="d in ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']" :key="d" aria-hidden="true">{{ d }}</span>
		</div>
		<div class="mt-2 grid grid-cols-7 gap-1 sm:gap-1.5">
			<template v-for="(c, i) in cells" :key="i">
				<div v-if="!c" />
				<button
					v-else
					class="relative mx-auto grid aspect-square w-full max-w-10 place-items-center rounded-lg text-[15px] transition"
					:class="[
						selected === c.date ? '!bg-brand-500 !text-white' : tone(c.date),
						c.date === todayIso ? '!bg-brand-800 !text-white font-bold shadow-md' : '',
						c.date === todayIso && selected === c.date ? 'ring-2 ring-inset ring-white/80' : '',
						c.date > todayIso ? 'opacity-40' : '',
					]"
					:aria-label="`${formatDate(c.date)}${holidays[c.date] ? ', ' + holidayLabel(holidays[c.date]) : ''}${statuses[c.date] ? ': ' + statuses[c.date] : ''}${marks?.[c.date]?.length ? ', ' + marks[c.date].map((k) => GAP_META[k].label).join(', ') : ''}`"
					:aria-pressed="selected === c.date"
					:aria-current="c.date === todayIso ? 'date' : undefined"
					@click="selected = selected === c.date ? null : c.date"
				>
					{{ c.day }}
					<span
						v-if="holidays[c.date]"
						class="holiday-icon pointer-events-none absolute -right-1 -top-1.5 text-[13px] leading-none drop-shadow-sm sm:text-[15px]"
						:class="`motion-${holidays[c.date].motion}`"
						:style="{ animationDelay: `${(c.day % 5) * 0.35}s` }"
						aria-hidden="true"
						>{{ holidays[c.date].emoji }}</span
					>
					<span v-if="marks?.[c.date]?.length" class="absolute bottom-0.5 left-1/2 flex -translate-x-1/2 gap-0.5" aria-hidden="true">
						<span v-for="k in marks[c.date]" :key="k" class="h-1.5 w-1.5 rounded-full ring-1 ring-white" :class="GAP_META[k].dot" />
					</span>
				</button>
			</template>
		</div>
		<ul v-if="monthHolidays.length" class="mt-3 flex flex-wrap justify-center gap-1.5" aria-label="Holidays this month">
			<li
				v-for="h in monthHolidays"
				:key="h.date"
				class="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[12px] text-ink-800 ring-1 ring-inset"
				:class="[h.session ? 'bg-white ring-amber-200' : 'bg-amber-50 ring-amber-200', h.date < todayIso ? 'opacity-60' : '']"
			>
				<span class="holiday-icon text-[14px] leading-none" :class="`motion-${h.motion}`" aria-hidden="true">{{ h.emoji }}</span>
				<span class="tabular font-medium">{{ Number(h.date.slice(8)) }}</span>
				<span>{{ holidayLabel(h) }}</span>
			</li>
		</ul>
		<div v-if="legend" class="mt-3 flex flex-wrap justify-center gap-x-4 gap-y-1 text-[12px] text-ink-600">
			<span class="inline-flex items-center gap-1.5"><span class="h-3 w-3 rounded bg-success-soft ring-1 ring-success/30" />Present</span>
			<span class="inline-flex items-center gap-1.5"><span class="h-3 w-3 rounded bg-danger-soft ring-1 ring-danger/30" />Absent</span>
			<span class="inline-flex items-center gap-1.5"><span class="h-3 w-3 rounded bg-warning-soft ring-1 ring-warning/40" />Leave</span>
			<span class="inline-flex items-center gap-1.5"><span class="h-3 w-3 rounded bg-violet-100 ring-1 ring-violet-300" />No class</span>
			<span class="inline-flex items-center gap-1.5"><span class="h-3 w-3 rounded bg-gradient-to-br from-success-soft from-50% to-white to-50% ring-1 ring-success/30" />Half day</span>
			<span class="inline-flex items-center gap-1.5"><span class="h-3 w-3 rounded bg-amber-100 ring-1 ring-amber-200" />Holiday</span>
			<template v-if="marks"><span v-for="k in GAP_KINDS" :key="k" class="inline-flex items-center gap-1.5"><span class="h-2 w-2 rounded-full" :class="GAP_META[k].dot" />{{ GAP_META[k].label }}</span></template>
		</div>
	</section>
</template>

<style scoped>
.holiday-icon {
	display: inline-block;
	animation-duration: 2.4s;
	animation-iteration-count: infinite;
	animation-timing-function: ease-in-out;
	transform-origin: 50% 90%;
}
.motion-bob {
	animation-name: holiday-bob;
}
.motion-sway {
	animation-name: holiday-sway;
}
.motion-flicker {
	animation-name: holiday-flicker;
	animation-duration: 1.6s;
}
.motion-wave {
	animation-name: holiday-wave;
	transform-origin: 0% 50%;
}
.motion-pop {
	animation-name: holiday-pop;
}
@keyframes holiday-bob {
	0%, 100% { transform: translateY(0); }
	50% { transform: translateY(-3px); }
}
@keyframes holiday-sway {
	0%, 100% { transform: rotate(-10deg); }
	50% { transform: rotate(10deg); }
}
@keyframes holiday-flicker {
	0%, 100% { transform: scale(1); filter: brightness(1); }
	30% { transform: scale(1.12); filter: brightness(1.25); }
	60% { transform: scale(0.96); filter: brightness(0.95); }
}
@keyframes holiday-wave {
	0%, 100% { transform: skewY(0deg) rotate(0deg); }
	50% { transform: skewY(-6deg) rotate(-4deg); }
}
@keyframes holiday-pop {
	0%, 70%, 100% { transform: scale(1) rotate(0deg); }
	80% { transform: scale(1.3) rotate(-8deg); }
	90% { transform: scale(0.95) rotate(6deg); }
}
@media (prefers-reduced-motion: reduce) {
	.holiday-icon {
		animation: none;
	}
}
</style>
