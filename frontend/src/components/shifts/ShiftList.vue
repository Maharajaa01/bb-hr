<script setup lang="ts">
import { CalendarDays, Clock, MoonStar, Pencil } from "lucide-vue-next"

import type { PlannerShift } from "@/api/types"
import { formatDate } from "@/lib/format"
import { isOvernight, minutesLabel, periodOf, sessionsOf, shiftName, time12, workedMinutes } from "@/lib/shifts"

/** One card per shift: big 12-hour time range, length, dates; optional Edit button. */
const props = defineProps<{ shifts: PlannerShift[]; today: string; editable?: boolean }>()
const emit = defineEmits<{ edit: [shift: PlannerShift] }>()

/** "Morning", or "Morning + Evening" for a split shift */
function periods(s: PlannerShift) {
	return [...new Set(sessionsOf(s).map((x) => periodOf(x.start).label))].join(" + ")
}
function ranges(s: PlannerShift) {
	return sessionsOf(s).map((x) => `${time12(x.start)} – ${time12(x.end)}`)
}
/** the name is worth showing only when it says more than the timings */
function plainName(s: PlannerShift) {
	return s.shift_type === "BBA " + sessionsOf(s).map((x) => `${time12(x.start)} - ${time12(x.end)}`).join(" & ") || s.shift_type === shiftName(s.start, s.end)
}

function dates(s: PlannerShift) {
	const from = formatDate(s.from_date, { year: false })
	if (s.from_date > props.today) return s.to_date ? `${from} to ${formatDate(s.to_date, { year: false })}` : `Starts ${from}`
	return s.to_date ? `Since ${from} · until ${formatDate(s.to_date, { year: false })}` : `Since ${from} · no end date`
}
</script>

<template>
	<ul class="space-y-2">
		<li v-for="s in shifts" :key="s.assignment" class="flex items-stretch overflow-hidden rounded-2xl border border-ink-200 bg-white">
			<span class="w-1.5 shrink-0" :class="periodOf(s.start).bar" aria-hidden="true" />
			<div class="flex min-w-0 flex-1 items-center gap-2.5 p-3 xs:gap-3">
				<span class="hidden h-10 w-10 shrink-0 place-items-center rounded-xl xs:grid" :class="periodOf(s.start).soft">
					<component :is="periodOf(s.start).icon" class="h-5 w-5" />
				</span>
				<div class="min-w-0 flex-1">
					<p class="tabular flex flex-wrap items-baseline gap-x-2 text-[15px] font-bold leading-tight text-ink-900 xs:text-[17px]">
						<template v-for="(r, i) in ranges(s)" :key="i"><span v-if="i" class="text-[13px] font-medium text-ink-400">&amp;</span><span class="whitespace-nowrap">{{ r }}</span></template>
					</p>
					<p class="mt-0.5 flex flex-wrap items-center gap-x-2.5 text-[12px] text-ink-600">
						<span class="font-semibold text-ink-800">{{ periods(s) }}</span>
						<span class="inline-flex items-center gap-1"><Clock class="h-3 w-3" /> {{ minutesLabel(workedMinutes(s)) }}</span>
						<span class="inline-flex items-center gap-1"><CalendarDays class="h-3 w-3" /> {{ dates(s) }}</span>
						<span v-if="sessionsOf(s).some((x) => isOvernight(x.start, x.end))" class="inline-flex items-center gap-1 text-indigo-700"><MoonStar class="h-3 w-3" /> Ends next day</span>
					</p>
					<p v-if="!plainName(s)" class="mt-0.5 truncate text-[12px] text-ink-500">{{ s.shift_type }}</p>
				</div>
				<button v-if="editable" type="button" class="inline-flex shrink-0 items-center gap-1 rounded-xl border border-ink-200 px-2.5 py-2 text-[13px] font-medium text-brand-600 hover:bg-brand-50" :aria-label="`Edit ${ranges(s).join(' and ')} shift`" @click="emit('edit', s)">
					<Pencil class="h-3.5 w-3.5" /> Edit
				</button>
			</div>
		</li>
	</ul>
</template>
