<script setup lang="ts">
import { CheckCircle2 } from "lucide-vue-next"
import { computed, ref, watch } from "vue"

import { ApiError, call } from "@/api/client"
import type { PermissionRequest, PermissionStatus } from "@/api/types"
import RequestCard from "@/components/permissions/RequestCard.vue"
import AppBar from "@/components/ui/AppBar.vue"
import AppButton from "@/components/ui/AppButton.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import Segmented from "@/components/ui/Segmented.vue"
import Sheet from "@/components/ui/Sheet.vue"
import Skeleton from "@/components/ui/Skeleton.vue"
import { useResource } from "@/composables/useResource"
import { titleCase } from "@/lib/format"
import { whenLabel } from "@/lib/permissions"
import { useToasts } from "@/stores/toast"

const toasts = useToasts()
const status = ref<PermissionStatus>("Pending")
const { data, error, loading, reload } = useResource((signal) => call<{ rows: PermissionRequest[]; pending: number }>("permissions.get_approvals", { status: status.value }, { signal }))
watch(status, () => reload())

const options = computed(() => [
	{ value: "Pending" as PermissionStatus, label: `Pending${data.value?.pending ? ` · ${data.value.pending}` : ""}` },
	{ value: "Approved" as PermissionStatus, label: "Approved" },
	{ value: "Rejected" as PermissionStatus, label: "Rejected" },
])

const busy = ref<string | null>(null)
const rejecting = ref<PermissionRequest | null>(null)
const rejectOpen = ref(false)
const remark = ref("")

const approving = ref<PermissionRequest | null>(null)
const approveOpen = ref(false)
const confirmed = ref(false)

async function decide(r: PermissionRequest, action: "approve" | "reject", remarks?: string) {
	busy.value = r.name
	try {
		await call("permissions.decide", { name: r.name, action, remarks, confirmed: action === "approve" ? 1 : 0 }, { method: "POST" })
		toasts.success(action === "approve" ? "Approved" : "Rejected", `${titleCase(r.employee_name)} · ${r.permission_type}`)
		rejectOpen.value = false
		approveOpen.value = false
		await reload()
	} catch (e) {
		toasts.error(e instanceof ApiError && e.title ? e.title : "Could not save", e instanceof Error ? e.message : String(e))
	} finally {
		busy.value = null
	}
}

function askApprove(r: PermissionRequest) {
	approving.value = r
	confirmed.value = false
	approveOpen.value = true
}

function askReject(r: PermissionRequest) {
	rejecting.value = r
	remark.value = ""
	rejectOpen.value = true
}
</script>

<template>
	<div>
		<AppBar title="Approvals" subtitle="Leave and permission requests from your team" />
		<Segmented v-model="status" :options="options" label="Status" class="mb-4" />

		<ErrorState v-if="error" :error="error" :retrying="loading" @retry="reload" />
		<Skeleton v-else-if="!data" card :lines="6" />
		<div v-else class="space-y-2.5" :class="loading ? 'opacity-60' : ''">
			<RequestCard v-for="r in data.rows" :key="r.name" :request="r" show-employee>
				<template v-if="r.can_decide">
					<AppButton size="sm" class="flex-1" :loading="busy === r.name" @click="askApprove(r)">Approve</AppButton>
					<AppButton size="sm" variant="secondary" class="flex-1 !text-danger" :disabled="busy === r.name" @click="askReject(r)">Reject</AppButton>
				</template>
			</RequestCard>
			<div v-if="!data.rows.length" class="card"><EmptyState :icon="CheckCircle2" spot="leave" :title="status === 'Pending' ? 'Nothing waiting' : 'Nothing here'" :description="status === 'Pending' ? 'New requests from your team show up here.' : undefined" /></div>
		</div>

		<Sheet v-model="approveOpen" title="Approve request">
			<form v-if="approving" class="space-y-4" @submit.prevent="confirmed && decide(approving, 'approve')">
				<p class="break-words text-[14px] text-ink-700"><strong>{{ titleCase(approving.employee_name) }}</strong> · {{ approving.permission_type }}<br /><span class="text-ink-500">{{ whenLabel(approving) }}</span></p>
				<label class="flex items-start gap-3 rounded-xl border border-ink-200 p-3">
					<input v-model="confirmed" type="checkbox" class="mt-0.5 h-5 w-5 shrink-0 accent-brand-600" required />
					<span class="text-[14px] text-ink-700">I confirm that I have asked permission from the <strong>Manager</strong> and <strong>Senior Manager</strong> for this request.</span>
				</label>
				<AppButton type="submit" block :loading="busy === approving.name" :disabled="!confirmed">Confirm &amp; approve</AppButton>
			</form>
		</Sheet>

		<Sheet v-model="rejectOpen" title="Reject request">
			<form v-if="rejecting" class="space-y-4" @submit.prevent="decide(rejecting, 'reject', remark.trim())">
				<p class="break-words text-[14px] text-ink-700"><strong>{{ titleCase(rejecting.employee_name) }}</strong> · {{ rejecting.permission_type }}<br /><span class="text-ink-500">{{ whenLabel(rejecting) }}</span></p>
				<label class="block"><span class="label">Why? (they will see this)</span><textarea v-model="remark" rows="3" class="field" maxlength="500" required /></label>
				<p class="text-[13px] text-ink-500">A rejected request counts as no permission: 2x pay cut for that time.</p>
				<AppButton type="submit" variant="danger" block :loading="busy === rejecting.name" :disabled="!remark.trim()">Reject</AppButton>
			</form>
		</Sheet>
	</div>
</template>
