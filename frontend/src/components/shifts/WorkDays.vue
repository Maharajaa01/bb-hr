<script setup lang="ts">
import { CalendarDays } from "lucide-vue-next"
import { computed } from "vue"

import { WEEKDAYS, workDaysLabel } from "@/lib/shifts"

/** The weekdays an employee comes in: seven day pills (working ones filled) and a label like "Sunday only". */
const props = defineProps<{ days: number[]; compact?: boolean }>()
const on = computed(() => new Set(props.days))
const label = computed(() => workDaysLabel(props.days))
</script>

<template>
	<div class="flex flex-wrap items-center gap-x-2 gap-y-1" :aria-label="`Works ${label}`">
		<span class="flex gap-0.5" aria-hidden="true">
			<span
				v-for="(d, i) in WEEKDAYS"
				:key="d"
				:title="`${d}: ${on.has(i) ? 'working day' : 'off'}`"
				class="grid place-items-center rounded-md font-semibold"
				:class="[compact ? 'h-5 w-5 text-[10px]' : 'h-7 w-9 text-[11px]', on.has(i) ? 'bg-brand-500 text-white' : 'bg-ink-100 text-ink-400 line-through decoration-ink-300']"
			>{{ compact ? d[0] : d.slice(0, 3) }}</span>
		</span>
		<span class="inline-flex items-center gap-1 font-medium text-ink-700" :class="compact ? 'text-[12px]' : 'text-[13px]'">
			<CalendarDays v-if="!compact" class="h-3.5 w-3.5 text-brand-500" /> {{ label }}
		</span>
	</div>
</template>
