<script setup lang="ts">
import { CalendarDays, Clock, MoonStar, Pencil } from "lucide-vue-next"

import type { PlannerShift } from "@/api/types"
import { formatDate } from "@/lib/format"
import { duration, isOvernight, periodOf, shiftName, time12 } from "@/lib/shifts"

/** One card per shift: big 12-hour time range, length, dates; optional Edit button. */
const props = defineProps<{ shifts: PlannerShift[]; today: string; editable?: boolean }>()
const emit = defineEmits<{ edit: [shift: PlannerShift] }>()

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
			<div class="flex min-w-0 flex-1 items-center gap-3 p-3">
				<span class="grid h-10 w-10 shrink-0 place-items-center rounded-xl" :class="periodOf(s.start).soft">
					<component :is="periodOf(s.start).icon" class="h-5 w-5" />
				</span>
				<div class="min-w-0 flex-1">
					<p class="tabular text-[17px] font-bold leading-tight text-ink-900">{{ time12(s.start) }} – {{ time12(s.end) }}</p>
					<p class="mt-0.5 flex flex-wrap items-center gap-x-2.5 text-[12px] text-ink-600">
						<span class="font-semibold text-ink-800">{{ periodOf(s.start).label }}</span>
						<span class="inline-flex items-center gap-1"><Clock class="h-3 w-3" /> {{ duration(s.start, s.end) }}</span>
						<span class="inline-flex items-center gap-1"><CalendarDays class="h-3 w-3" /> {{ dates(s) }}</span>
						<span v-if="isOvernight(s.start, s.end)" class="inline-flex items-center gap-1 text-indigo-700"><MoonStar class="h-3 w-3" /> Ends next day</span>
					</p>
					<p v-if="s.shift_type !== shiftName(s.start, s.end)" class="mt-0.5 truncate text-[12px] text-ink-500">{{ s.shift_type }}</p>
				</div>
				<button v-if="editable" type="button" class="inline-flex shrink-0 items-center gap-1 rounded-xl border border-ink-200 px-2.5 py-2 text-[13px] font-medium text-brand-600 hover:bg-brand-50" :aria-label="`Edit ${time12(s.start)} to ${time12(s.end)} shift`" @click="emit('edit', s)">
					<Pencil class="h-3.5 w-3.5" /> Edit
				</button>
			</div>
		</li>
	</ul>
</template>
