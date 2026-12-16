<script setup lang="ts">
import { CircleCheck, CircleX } from "lucide-vue-next"

import type { SessionKey, TeamSession } from "@/api/types"
import { formatTime } from "@/lib/format"
import { SESSION_LABEL, SESSION_STATUS } from "@/lib/sessions"
import { timeRange } from "@/lib/shifts"

/** `focus` dims the shifts of other sessions */
defineProps<{ sessions: TeamSession[]; focus?: SessionKey | "" }>()
</script>

<template>
	<div class="flex flex-wrap gap-1.5">
		<span
			v-for="s in sessions"
			:key="`${s.shift_type}-${s.start}`"
			class="inline-flex max-w-full items-center gap-1 rounded-full border px-2 py-0.5 text-[11.5px] font-medium leading-snug"
			:class="[SESSION_STATUS[s.status].chip, focus && s.session !== focus ? 'opacity-50' : '']"
			:title="`${s.shift_type} · ${timeRange(s.start, s.end)}`"
		>
			<CircleCheck v-if="s.status === 'present'" class="h-3 w-3" /><CircleX v-else-if="s.status === 'absent'" class="h-3 w-3" />
			{{ SESSION_LABEL[s.session] }}: {{ SESSION_STATUS[s.status].label }}<template v-if="s.first_in"> · {{ formatTime(s.first_in) }}</template>
		</span>
	</div>
</template>
