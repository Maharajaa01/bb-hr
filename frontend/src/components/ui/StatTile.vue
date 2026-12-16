<script setup lang="ts">
import { Check, X } from "lucide-vue-next"
import type { Component } from "vue"

defineProps<{
	label: string
	value: string | number
	hint?: string
	icon?: Component
	tone?: "neutral" | "success" | "warning" | "danger" | "info" | "gold"
	active?: boolean
	clickable?: boolean
	/** with / without permission counts, shown as two small chips in place of the hint */
	split?: { with: number; without: number }
}>()
</script>

<template>
	<component
		:is="clickable ? 'button' : 'div'"
		class="card flex min-w-0 flex-col p-3 text-left transition"
		:class="[clickable ? 'hover:border-brand-300' : '', active ? 'border-brand-500 ring-1 ring-brand-500' : '']"
		:type="clickable ? 'button' : undefined"
		:aria-pressed="clickable ? !!active : undefined"
	>
		<div class="flex items-center gap-2 text-[13px] text-ink-500">
			<span
				v-if="icon"
				class="hidden h-6 w-6 shrink-0 place-items-center rounded-lg xs:grid"
				:class="{
					neutral: 'bg-ink-100 text-ink-600',
					success: 'bg-success-soft text-success',
					warning: 'bg-warning-soft text-warning-deep',
					danger: 'bg-danger-soft text-danger',
					info: 'bg-lavender text-lavender-deep',
					gold: 'bg-brand-50 text-brand-500',
				}[tone ?? 'neutral']"
			>
				<component :is="icon" class="h-3.5 w-3.5" />
			</span>
			<span class="truncate">{{ label }}</span>
		</div>
		<div class="tabular mt-1.5 text-2xl font-semibold text-ink-900">{{ value }}</div>
		<div v-if="split" class="mt-2 space-y-1">
			<div
				class="flex items-center justify-between gap-2 rounded-md px-2 py-1 text-[11px]"
				:class="split.with ? 'bg-success-soft text-success' : 'bg-ink-50 text-ink-400'"
			>
				<span class="flex min-w-0 items-center gap-1 font-medium"><Check class="h-3 w-3 shrink-0" stroke-width="3" /><span class="truncate">With permission</span></span>
				<span class="tabular text-[13px] font-bold">{{ split.with }}</span>
			</div>
			<div
				class="flex items-center justify-between gap-2 rounded-md px-2 py-1 text-[11px]"
				:class="split.without ? 'bg-danger-soft text-danger' : 'bg-ink-50 text-ink-400'"
			>
				<span class="flex min-w-0 items-center gap-1 font-medium"><X class="h-3 w-3 shrink-0" stroke-width="3" /><span class="truncate">Without permission</span></span>
				<span class="tabular text-[13px] font-bold">{{ split.without }}</span>
			</div>
		</div>
		<div v-else-if="hint" class="mt-0.5 truncate text-xs text-ink-500">{{ hint }}</div>
	</component>
</template>
