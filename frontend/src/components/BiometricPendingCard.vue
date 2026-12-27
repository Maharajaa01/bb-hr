<script setup lang="ts">
import { ChevronRight, Fingerprint, Phone } from "lucide-vue-next"
import { computed } from "vue"

import { call } from "@/api/client"
import type { BiometricPendingPerson, BiometricUnregistered } from "@/api/types"
import Avatar from "@/components/ui/Avatar.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import Skeleton from "@/components/ui/Skeleton.vue"
import { useResource } from "@/composables/useResource"
import { formatDate, titleCase } from "@/lib/format"

/** Home screen card for HR / the MD: staff who have never punched on a biometric machine.
 * Only the summary shows on the home screen; the list of names opens on its own page. */
const { data, error, loading, reload } = useResource((signal) => call<BiometricUnregistered>("checkin_report.get_biometric_unregistered", {}, { signal }))
/** `full`: shown on its own page, list always open. Otherwise the summary card on Home links to that page. */
const props = defineProps<{ full?: boolean }>()

const people = computed(() => data.value?.employees ?? [])
const percent = computed(() => (data.value?.total ? Math.round((data.value.registered / data.value.total) * 100) : 0))

function hint(p: BiometricPendingPerson) {
	if (p.mobile_checkins) return `Checks in on mobile (${p.mobile_checkins})`
	if (p.last_checkin) return `Last check-in ${formatDate(p.last_checkin)}`
	if (p.date_of_joining) return `Joined ${formatDate(p.date_of_joining, { year: true })}`
	return "No check-ins yet"
}
</script>

<template>
	<Skeleton v-if="loading && !data" card :lines="3" />
	<ErrorState v-else-if="error && !data && props.full" :error="error" @retry="reload" />
	<section v-else-if="data?.device && people.length" class="overflow-hidden rounded-2xl border border-ink-200/90 bg-white shadow-card">
		<div class="flex items-start gap-3 px-4 pb-3 pt-4 sm:px-5">
			<span class="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-warning-soft text-warning-deep">
				<Fingerprint class="h-5 w-5" />
			</span>
			<div class="min-w-0 flex-1">
				<h2 class="section-title">Biometric not registered</h2>
				<p class="mt-0.5 text-[13px] text-ink-500">
					{{ people.length }} {{ people.length === 1 ? "person has" : "people have" }} never punched on the biometric machine. Ask them to register.
				</p>
			</div>
		</div>
		<div class="px-4 pb-3 sm:px-5">
			<div class="h-1.5 overflow-hidden rounded-full bg-ink-100" role="progressbar" :aria-valuenow="percent" aria-valuemin="0" aria-valuemax="100">
				<div class="h-full rounded-full bg-success" :style="{ width: `${percent}%` }" />
			</div>
			<p class="tabular mt-1 text-xs text-ink-500">{{ data.registered }} of {{ data.total }} registered</p>
		</div>

		<ul v-if="props.full" id="biometric-pending-list" class="divide-y divide-ink-100 border-t border-ink-100">
			<li v-for="p in people" :key="p.employee" class="flex items-center gap-3 px-4 py-2.5 sm:px-5">
				<Avatar :name="p.employee_name" :image="p.image" size="sm" />
				<div class="min-w-0 flex-1">
					<p class="truncate text-sm font-medium text-ink-800">{{ titleCase(p.employee_name) }}</p>
					<p class="truncate text-xs text-ink-500">
						{{ titleCase(p.designation) || "Employee" }} · {{ hint(p) }}
					</p>
				</div>
				<span v-if="p.device_id" class="tabular shrink-0 rounded-md bg-ink-100 px-1.5 py-0.5 text-[11px] font-medium text-ink-600" title="User ID on the biometric machine">ID {{ p.device_id }}</span>
				<a
					v-if="p.cell_number"
					:href="`tel:${p.cell_number}`"
					class="grid h-9 w-9 shrink-0 place-items-center rounded-full text-brand-500 hover:bg-brand-50"
					:aria-label="`Call ${titleCase(p.employee_name)}`"
				>
					<Phone class="h-4 w-4" />
				</a>
			</li>
		</ul>

		<RouterLink
			v-if="!props.full"
			to="/biometric-pending"
			class="flex w-full items-center justify-center gap-1 border-t border-ink-100 py-2.5 text-[13px] font-medium text-brand-500 hover:bg-ink-50"
		>
			View {{ people.length }} {{ people.length === 1 ? "person" : "people" }}
			<ChevronRight class="h-4 w-4" />
		</RouterLink>
	</section>
	<div v-else-if="props.full && data" class="card"><EmptyState title="Everyone is registered" description="Every employee has punched on the biometric machine." /></div>
</template>
