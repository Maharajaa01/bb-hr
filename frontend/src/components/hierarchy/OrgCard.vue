<script setup lang="ts">
import { MapPin } from "lucide-vue-next"
import { computed } from "vue"

import type { OrgNode } from "@/lib/hierarchy"
import Avatar from "@/components/ui/Avatar.vue"
import { titleCase } from "@/lib/format"

/** One person on the chart: photo, chart title, name, designation. */
const props = defineProps<{ node: OrgNode; me?: string | null; match?: boolean }>()
const isMe = computed(() => props.node.name === props.me)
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
		class="relative w-44 rounded-2xl border bg-white px-3 pb-3 pt-4 text-center shadow-card transition"
		:class="isMe ? 'border-brand-500 ring-4 ring-brand-100' : match ? 'border-warning ring-4 ring-warning-soft' : 'border-ink-200'"
	>
		<span
			v-if="isMe"
			class="absolute -top-3 left-1/2 inline-flex -translate-x-1/2 items-center gap-1 whitespace-nowrap rounded-full bg-brand-500 px-2.5 py-0.5 text-[11px] font-semibold text-white shadow-fab"
		>
			<MapPin class="h-3 w-3" /> You are here
		</span>
		<Avatar :name="node.employee_name" :image="node.image" size="xl" class="mx-auto" :class="isMe ? 'ring-2 ring-brand-300 ring-offset-2' : ''" />
		<p v-if="node.title" class="mt-2 text-[11px] font-bold uppercase leading-tight tracking-wide text-danger">{{ node.title }}</p>
		<p class="mt-1 text-[14px] font-semibold leading-tight text-ink-900" :class="node.title ? '' : 'mt-2'">{{ titleCase(node.employee_name) }}</p>
		<p v-if="designation" class="mt-0.5 text-[12px] leading-tight text-ink-500">{{ designation }}</p>
	</div>
</template>
