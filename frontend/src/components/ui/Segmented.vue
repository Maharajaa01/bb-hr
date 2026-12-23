<script setup lang="ts" generic="T extends string">
/** `stack`: on phones the options sit one under another (full width) instead of scrolling sideways. */
defineProps<{ options: { value: T; label: string }[]; label?: string; stack?: boolean }>()
const model = defineModel<T>({ required: true })
</script>

<template>
	<div
		class="no-scrollbar max-w-full rounded-xl bg-brand-100 p-1"
		:class="stack ? 'flex w-full flex-col gap-0.5 sm:inline-flex sm:w-auto sm:flex-row sm:gap-0 sm:overflow-x-auto' : 'inline-flex overflow-x-auto'"
		role="radiogroup"
		:aria-label="label"
	>
		<button
			v-for="o in options"
			:key="o.value"
			type="button"
			role="radio"
			:aria-checked="model === o.value"
			class="shrink-0 whitespace-nowrap rounded-lg px-1.5 py-1.5 text-[13px] font-semibold transition xs:px-2.5 sm:px-3 sm:text-sm"
			:class="[stack && 'max-sm:px-3 max-sm:py-2 max-sm:text-left', model === o.value ? 'bg-white text-brand-700 shadow-sm' : 'text-ink-500 hover:text-brand-700']"
			@click="model = o.value"
		>
			{{ o.label }}
		</button>
	</div>
</template>
