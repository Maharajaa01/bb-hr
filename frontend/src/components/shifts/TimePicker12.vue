<script setup lang="ts">
import { computed } from "vue"

import { fromParts, toParts, type Meridiem } from "@/lib/shifts"

/**
 * 12-hour time picker (hour, minute, AM/PM). The browser's own time box shows 24-hour
 * time on many phones; this one always reads like a normal clock. v-model stays "HH:MM".
 */
const props = defineProps<{ label: string }>()
const model = defineModel<string>({ required: true })

const parts = computed(() => toParts(model.value))
const HOURS = Array.from({ length: 12 }, (_, i) => i + 1)
const minutes = computed(() => {
	const list = Array.from({ length: 12 }, (_, i) => i * 5)
	if (!list.includes(parts.value.minute)) list.push(parts.value.minute)
	return list.sort((a, b) => a - b)
})

function set(change: Partial<{ hour: number; minute: number; meridiem: Meridiem }>) {
	model.value = fromParts({ ...parts.value, ...change })
}
const id = `tp-${Math.random().toString(36).slice(2, 8)}`
</script>

<template>
	<fieldset class="rounded-2xl border border-ink-200 bg-white p-3">
		<legend class="sr-only">{{ props.label }}</legend>
		<p class="mb-2 text-[13px] font-medium text-ink-500" aria-hidden="true">{{ props.label }}</p>
		<div class="flex min-w-0 items-center gap-1.5">
			<label :for="`${id}-h`" class="sr-only">{{ props.label }} hour</label>
			<select :id="`${id}-h`" class="field tabular h-12 w-[4.5rem] min-w-0 shrink px-2 text-center text-lg font-semibold" :value="parts.hour" @change="set({ hour: +($event.target as HTMLSelectElement).value })">
				<option v-for="h in HOURS" :key="h" :value="h">{{ h }}</option>
			</select>
			<span class="text-lg font-semibold text-ink-400" aria-hidden="true">:</span>
			<label :for="`${id}-m`" class="sr-only">{{ props.label }} minutes</label>
			<select :id="`${id}-m`" class="field tabular h-12 w-[4.5rem] min-w-0 shrink px-2 text-center text-lg font-semibold" :value="parts.minute" @change="set({ minute: +($event.target as HTMLSelectElement).value })">
				<option v-for="m in minutes" :key="m" :value="m">{{ String(m).padStart(2, "0") }}</option>
			</select>
			<div class="ml-auto inline-flex shrink-0 rounded-xl bg-ink-100 p-1" role="radiogroup" :aria-label="`${props.label} AM or PM`">
				<button
					v-for="x in ['AM', 'PM'] as const"
					:key="x"
					type="button"
					role="radio"
					:aria-checked="parts.meridiem === x"
					class="h-10 rounded-lg px-2.5 text-sm xs:px-3 font-bold transition"
					:class="parts.meridiem === x ? 'bg-brand-500 text-white shadow-sm' : 'text-ink-500 hover:text-ink-800'"
					@click="set({ meridiem: x })"
				>
					{{ x }}
				</button>
			</div>
		</div>
	</fieldset>
</template>
