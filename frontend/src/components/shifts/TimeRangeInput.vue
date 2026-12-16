<script setup lang="ts">
import { ArrowRight, Clock, MoonStar } from "lucide-vue-next"
import { computed } from "vue"

import { duration, isOvernight, periodOf, time12 } from "@/lib/shifts"

import TimePicker12 from "./TimePicker12.vue"

/** Start / end pickers (12-hour, AM/PM) with a live summary: period, length, past-midnight note. */
const start = defineModel<string>("start", { required: true })
const end = defineModel<string>("end", { required: true })

const valid = computed(() => !!start.value && !!end.value && start.value !== end.value)
const period = computed(() => periodOf(start.value || "09:00"))
</script>

<template>
	<div>
		<div class="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
			<TimePicker12 v-model="start" label="Start time" />
			<TimePicker12 v-model="end" label="End time" />
		</div>
		<div v-if="valid" class="mt-2.5 flex flex-wrap items-center gap-x-3 gap-y-1.5 rounded-xl bg-ink-50 px-3 py-2 text-[13px]">
			<span class="inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-medium" :class="period.chip">
				<component :is="period.icon" class="h-3.5 w-3.5" /> {{ period.label }}
			</span>
			<span class="tabular inline-flex items-center gap-1 font-semibold text-ink-800">{{ time12(start) }} <ArrowRight class="h-3.5 w-3.5 text-ink-400" /> {{ time12(end) }}</span>
			<span class="inline-flex items-center gap-1 text-ink-600"><Clock class="h-3.5 w-3.5" /> {{ duration(start, end) }}</span>
			<span v-if="isOvernight(start, end)" class="inline-flex items-center gap-1 text-indigo-700"><MoonStar class="h-3.5 w-3.5" /> Ends next day</span>
		</div>
		<p v-else-if="start && end" class="mt-2 text-[13px] text-danger">Start and end cannot be the same.</p>
	</div>
</template>
