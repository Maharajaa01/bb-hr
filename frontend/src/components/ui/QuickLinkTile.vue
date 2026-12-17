<script lang="ts">
export type QuickLinkTone = "brand" | "success" | "warning" | "danger" | "lavender"

/** Background + icon colour for an icon tile; also used by the "+" action sheet. */
export const TONE_CLASS: Record<QuickLinkTone, string> = {
	brand: "bg-brand-50 text-brand-600 group-hover:bg-brand-100",
	success: "bg-success-soft text-success",
	warning: "bg-warning-soft text-warning-deep",
	danger: "bg-danger-soft text-danger",
	lavender: "bg-lavender text-lavender-deep",
}
</script>

<script setup lang="ts">
import { ChevronRight } from "lucide-vue-next"
import type { Component } from "vue"

const props = withDefaults(
	defineProps<{
		to: string
		label: string
		icon: Component
		tone?: QuickLinkTone
	}>(),
	{ tone: "brand" },
)
</script>

<template>
	<RouterLink
		:to="to"
		class="group flex flex-col items-center justify-center gap-2 rounded-2xl border border-ink-200/90 bg-white px-2.5 py-3 text-center shadow-card transition hover:border-brand-300 active:scale-[.98] lg:flex-row lg:justify-start lg:gap-3 lg:px-3.5 lg:py-3 lg:text-left lg:hover:shadow-lift"
	>
		<span class="grid h-10 w-10 shrink-0 place-items-center rounded-xl transition" :class="TONE_CLASS[props.tone]">
			<component :is="icon" class="h-5 w-5" :stroke-width="1.8" />
		</span>
		<span class="line-clamp-2 text-[13px] font-medium leading-tight text-ink-800 lg:flex-1 lg:text-[14px] lg:text-ink-900">{{ label }}</span>
		<ChevronRight class="hidden h-4 w-4 shrink-0 text-ink-300 transition group-hover:translate-x-0.5 group-hover:text-brand-500 lg:block" />
	</RouterLink>
</template>
