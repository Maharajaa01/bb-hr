<script setup lang="ts">
import { MapPin } from "lucide-vue-next"
import { computed, inject } from "vue"

import { GLOW_KEY, type OrgNode } from "@/lib/hierarchy"
import Avatar from "@/components/ui/Avatar.vue"
import { titleCase } from "@/lib/format"

/** One person on the chart: photo, chart title, name, designation. */
const props = defineProps<{ node: OrgNode; me?: string | null; match?: boolean; color?: string }>()
const isMe = computed(() => props.node.name === props.me)
const glow = inject(GLOW_KEY, null)
const glowing = computed(() => !!glow?.value && glow.value === props.node.name)
const designation = computed(() => {
	const d = titleCase(props.node.designation)
	const letters = (s: string) => s.toLowerCase().replace(/[^a-z]/g, "")
	const t = letters(props.node.title ?? "")
	return d && !(t && (letters(d).includes(t) || t.includes(letters(d)))) ? d : ""
})
</script>

<template>
	<div
		:data-emp="node.name"
		class="org-card relative w-44 rounded-2xl border px-3 pb-3 pt-4 text-center shadow-card transition"
		:class="[isMe ? 'border-brand-500 ring-4 ring-brand-100' : match ? 'border-warning ring-4 ring-warning-soft' : '', glowing && 'org-glow']"
		:style="{ '--c': color ?? '#048EFF', '--g': isMe ? '#048EFF' : '#F59E0B' }"
	>
		<span class="pointer-events-none absolute inset-x-0 top-0 h-1.5 rounded-t-2xl" :style="{ background: 'var(--c)' }" />
		<span
			v-if="isMe"
			class="absolute -top-3 left-1/2 inline-flex -translate-x-1/2 items-center gap-1 whitespace-nowrap rounded-full bg-brand-500 px-2.5 py-0.5 text-[11px] font-semibold text-white shadow-fab"
		>
			<MapPin class="h-3 w-3" /> You are here
		</span>
		<Avatar :name="node.employee_name" :image="node.image" size="xl" class="mx-auto ring-2 ring-offset-2" :style="{ '--tw-ring-color': isMe ? '#6DBAFF' : 'color-mix(in srgb, var(--c) 45%, white)' }" />
		<p v-if="node.title" class="mt-2 text-[11px] font-bold uppercase leading-tight tracking-wide text-danger">{{ node.title }}</p>
		<p class="mt-1 text-[14px] font-semibold leading-tight text-ink-900" :class="node.title ? '' : 'mt-2'">{{ titleCase(node.employee_name) }}</p>
		<p v-if="designation" class="mt-0.5 text-[12px] leading-tight text-ink-500">{{ designation }}</p>
	</div>
</template>
