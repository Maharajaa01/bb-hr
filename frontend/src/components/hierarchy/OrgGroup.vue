<script setup lang="ts">
import { MapPin, UsersRound } from "lucide-vue-next"
import { inject } from "vue"

import { GLOW_KEY, type OrgNode } from "@/lib/hierarchy"
import Avatar from "@/components/ui/Avatar.vue"
import { titleCase } from "@/lib/format"

/** A boxed list of staff on the chart, e.g. "Subject Staffs". */
const props = withDefaults(defineProps<{ label: string; members: OrgNode[]; me?: string | null; isMatch: (n: OrgNode) => boolean; color?: string }>(), { color: "#5B5BD6" })
const glow = inject(GLOW_KEY, null)

const letters = (s: string) => s.toLowerCase().replace(/[^a-z]/g, "")
/** Chart title and designation, without repeating one inside the other. */
function subtitle(n: OrgNode) {
	const d = titleCase(n.designation)
	if (!n.title) return d
	return d && !letters(d).includes(letters(n.title)) && !letters(n.title).includes(letters(d)) ? `${n.title} · ${d}` : n.title.length >= d.length ? n.title : d
}
</script>

<template>
	<div class="org-group w-60 overflow-hidden rounded-2xl border bg-white text-left shadow-card" :style="{ '--c': props.color }">
		<div class="org-group-head flex items-center gap-2 px-3 py-2">
			<UsersRound class="h-4 w-4 shrink-0" />
			<p class="min-w-0 flex-1 truncate text-[12px] font-bold uppercase tracking-wide">{{ label }}</p>
			<span class="tabular rounded-full bg-white px-2 py-0.5 text-[11px] font-semibold">{{ members.length }}</span>
		</div>
		<ul class="divide-y divide-ink-100">
			<li
				v-for="m in members"
				:key="m.name"
				:data-emp="m.name"
				class="relative flex items-center gap-2.5 px-3 py-2"
				:class="[m.name === me ? 'bg-brand-50' : isMatch(m) ? 'bg-warning-soft' : '', glow === m.name && 'org-glow-row']"
				:style="{ '--g': m.name === me ? '#048EFF' : '#F59E0B' }"
			>
				<Avatar :name="m.employee_name" :image="m.image" size="md" :class="m.name === me ? 'ring-2 ring-brand-400' : ''" />
				<div class="min-w-0 flex-1">
					<p class="truncate text-[13px] font-semibold leading-tight text-ink-900">{{ titleCase(m.employee_name) }}</p>
					<p v-if="subtitle(m)" class="truncate text-[11px] leading-tight text-ink-500">{{ subtitle(m) }}</p>
					<p v-if="m.name === me" class="mt-0.5 inline-flex items-center gap-0.5 text-[11px] font-semibold text-brand-600"><MapPin class="h-3 w-3" /> You are here</p>
				</div>
			</li>
		</ul>
	</div>
</template>
