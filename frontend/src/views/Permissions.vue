<script setup lang="ts">
import { ChevronDown, Info, Plus } from "lucide-vue-next"
import { computed, ref } from "vue"

import { ApiError, call } from "@/api/client"
import type { PermissionRequest, PermissionSummary } from "@/api/types"
import NewPermissionSheet from "@/components/permissions/NewPermissionSheet.vue"
import RequestCard from "@/components/permissions/RequestCard.vue"
import AppBar from "@/components/ui/AppBar.vue"
import AppButton from "@/components/ui/AppButton.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import Skeleton from "@/components/ui/Skeleton.vue"
import { useResource } from "@/composables/useResource"
import { formatDate, monthLabel } from "@/lib/format"
import { minutesLabel, PAY_RULE } from "@/lib/permissions"
import { time12 } from "@/lib/shifts"
import { useToasts } from "@/stores/toast"

const toasts = useToasts()
const sheet = ref(false)
const showDays = ref(false)
const cancelling = ref<string | null>(null)

const list = useResource((signal) => call<{ rows: PermissionRequest[]; rules_from: string | null }>("permissions.get_my_requests", {}, { signal }))
const summary = useResource((signal) => call<PermissionSummary>("permissions.get_my_summary", {}, { signal }))

const pending = computed(() => (list.data.value?.rows ?? []).filter((r) => r.status === "Pending"))
const past = computed(() => (list.data.value?.rows ?? []).filter((r) => r.status !== "Pending"))

function created() {
	void list.reload()
}

async function cancel(r: PermissionRequest) {
	if (!window.confirm("Cancel this request?")) return
	cancelling.value = r.name
	try {
		await call("permissions.cancel_request", { name: r.name }, { method: "POST" })
		toasts.success("Request cancelled")
		await list.reload()
	} catch (e) {
		toasts.error("Could not cancel", e instanceof ApiError ? e.message : String(e))
	} finally {
		cancelling.value = null
	}
}
</script>

<template>
	<div>
		<AppBar title="Permissions" subtitle="Leave, late arrival, early out and in-between" />

		<p class="mb-4 flex gap-2 rounded-xl bg-amber-50 p-3 text-[13px] text-amber-900"><Info class="mt-0.5 h-4 w-4 shrink-0" />{{ PAY_RULE }}</p>

		<AppButton block class="mb-5" @click="sheet = true"><Plus class="h-5 w-5" /> New request</AppButton>

		<!-- this month, as payroll will count it -->
		<section v-if="summary.data.value?.active && summary.data.value.totals" class="mb-6">
			<h2 class="section-title mb-3">{{ monthLabel(`${summary.data.value.month}-01`) }} so far</h2>
			<div class="grid grid-cols-3 gap-2.5">
				<div class="card p-3 text-center">
					<p class="text-xl font-semibold tabular" :class="summary.data.value.totals.absent_days ? 'text-danger' : ''">{{ summary.data.value.totals.absent_days }}</p>
					<p class="text-[12px] text-ink-500">Absent, no permission (2x)</p>
				</div>
				<div class="card p-3 text-center">
					<p class="text-xl font-semibold tabular">{{ minutesLabel(summary.data.value.totals.permitted_minutes) }}</p>
					<p class="text-[12px] text-ink-500">With permission (1x)</p>
				</div>
				<div class="card p-3 text-center">
					<p class="text-xl font-semibold tabular" :class="summary.data.value.totals.unpermitted_minutes ? 'text-danger' : ''">{{ minutesLabel(summary.data.value.totals.unpermitted_minutes) }}</p>
					<p class="text-[12px] text-ink-500">No permission (2x)</p>
				</div>
			</div>
			<button v-if="summary.data.value.days.length" class="mt-2 flex items-center gap-1 text-[13px] font-medium text-brand-600" :aria-expanded="showDays" @click="showDays = !showDays">
				<ChevronDown class="h-4 w-4 transition" :class="showDays ? 'rotate-180' : ''" /> {{ showDays ? "Hide" : "Show" }} day by day
			</button>
			<ul v-if="showDays" class="card mt-2 divide-y divide-ink-100">
				<li v-for="d in summary.data.value.days" :key="d.date" class="px-3.5 py-2.5 text-[14px]">
					<p class="font-medium">{{ formatDate(d.date, { weekday: true }) }}</p>
					<p v-if="d.status === 'absent' || d.absent_penalty" class="text-[13px]" :class="d.absent_penalty ? 'text-danger' : 'text-ink-500'">{{ d.note }}</p>
					<p v-else-if="d.status === 'no_class'" class="text-[13px] text-violet-800">No class all day (told by HR): unpaid, no penalty</p>
					<p v-if="d.no_class" class="text-[13px] text-violet-800">No class (told by HR): {{ minutesLabel(d.no_class) }} unpaid, no penalty</p>
					<p v-for="(g, i) in d.gaps" :key="i" class="text-[13px] text-ink-600">
						{{ g.label }} {{ time12(g.start) }} – {{ time12(g.end) }}:
						<span v-if="g.permitted">{{ minutesLabel(g.permitted) }} with permission</span><span v-if="g.permitted && g.unpermitted">, </span>
						<span v-if="g.unpermitted" class="text-danger">{{ minutesLabel(g.unpermitted) }} without</span>
					</p>
				</li>
			</ul>
		</section>

		<ErrorState v-if="list.error.value" :error="list.error.value" :retrying="list.loading.value" @retry="list.reload" />
		<Skeleton v-else-if="!list.data.value" card :lines="5" />
		<template v-else>
			<section v-if="pending.length" class="mb-6">
				<h2 class="section-title mb-3">Waiting for approval</h2>
				<div class="space-y-2.5">
					<RequestCard v-for="r in pending" :key="r.name" :request="r">
						<AppButton variant="secondary" size="sm" :loading="cancelling === r.name" @click="cancel(r)">Cancel request</AppButton>
					</RequestCard>
				</div>
			</section>
			<section>
				<h2 class="section-title mb-3">History</h2>
				<div class="space-y-2.5">
					<RequestCard v-for="r in past" :key="r.name" :request="r" />
				</div>
				<div v-if="!past.length && !pending.length" class="card"><EmptyState spot="leave" title="No requests yet" description="Ask for leave or a late / early / in-between permission before the time starts." /></div>
			</section>
		</template>

		<NewPermissionSheet v-model="sheet" @created="created" />
	</div>
</template>
