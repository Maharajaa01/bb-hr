<script setup lang="ts">
import { Clock3, DoorOpen, LogIn, LogOut, Plane } from "lucide-vue-next"
import { computed } from "vue"

import type { PermissionRequest } from "@/api/types"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import { titleCase } from "@/lib/format"
import { whenLabel } from "@/lib/permissions"

const props = defineProps<{ request: PermissionRequest; showEmployee?: boolean }>()
const icon = computed(() => ({ Leave: Plane, "Late Arrival": LogIn, "Early Exit": LogOut, "In Between": DoorOpen })[props.request.permission_type] ?? Clock3)
</script>

<template>
	<article class="card p-3.5">
		<div class="flex items-start gap-3">
			<span class="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-50 text-brand-600"><component :is="icon" class="h-5 w-5" /></span>
			<div class="min-w-0 flex-1">
				<p v-if="showEmployee" class="truncate font-semibold">{{ titleCase(request.employee_name) }}</p>
				<p class="text-[15px]" :class="showEmployee ? 'text-ink-700' : 'font-medium'">{{ request.permission_type }}</p>
				<p class="text-[13px] text-ink-500">{{ whenLabel(request) }}</p>
			</div>
			<StatusBadge :status="request.status" />
		</div>
		<p class="mt-2 whitespace-pre-line text-[14px] text-ink-700">{{ request.reason }}</p>
		<p v-if="!request.informed" class="mt-1.5 text-[13px] font-medium text-danger">Not informed beforehand: 2x pay cut even if approved</p>
		<p v-if="request.approver_remarks" class="mt-1.5 text-[13px] text-ink-500">Remark: {{ request.approver_remarks }}</p>
		<div v-if="$slots.default" class="mt-3 flex gap-2"><slot /></div>
	</article>
</template>
