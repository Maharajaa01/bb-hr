<script setup lang="ts">
import { Clock3, DoorOpen, LogOut } from "lucide-vue-next"

import type { AttendanceGap } from "@/api/types"
import { GAP_META, minutesLabel } from "@/lib/gaps"

defineProps<{ gaps: AttendanceGap[] }>()
const icons = { late: Clock3, early: LogOut, between: DoorOpen }
</script>

<template>
	<div class="flex flex-wrap gap-1.5">
		<span
			v-for="(g, i) in gaps"
			:key="i"
			class="inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11.5px] font-medium"
			:class="GAP_META[g.kind].chip"
			:title="`${GAP_META[g.kind].label} · ${g.from} – ${g.to} (session ${g.session})${g.permitted ? ` · ${minutesLabel(g.permitted)} with permission` : ''}`"
		>
			<component :is="icons[g.kind]" class="h-3 w-3" />
			{{ GAP_META[g.kind].label }} · {{ minutesLabel(g.minutes) }}
			<span class="font-normal opacity-80">({{ g.kind === "late" ? `in ${g.to}` : g.kind === "early" ? `out ${g.from}` : `${g.from} – ${g.to}` }})</span>
			<span v-if="g.permitted" class="font-normal opacity-80">· permitted</span>
		</span>
	</div>
</template>
