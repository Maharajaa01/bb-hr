<script setup lang="ts">
import { CalendarRange, ChevronRight, IndianRupee, Mail, Phone } from "lucide-vue-next"
import { computed, watch } from "vue"
import { RouterLink } from "vue-router"

import { call } from "@/api/client"
import type { StaffProfile } from "@/api/types"
import AppBar from "@/components/ui/AppBar.vue"
import Avatar from "@/components/ui/Avatar.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import Skeleton from "@/components/ui/Skeleton.vue"
import { useResource } from "@/composables/useResource"
import { formatDate, titleCase } from "@/lib/format"

const props = defineProps<{ employee: string }>()

const { data, error, loading, reload } = useResource((signal) =>
	call<StaffProfile>("team.get_employee_profile", { employee: props.employee }, { signal }),
)
// opening a manager or report from this page reuses the component
watch(() => props.employee, () => reload())

const e = computed(() => data.value?.employee)
const attendanceLink = computed(() => {
	if (!data.value?.can_view_attendance) return null
	return data.value.is_self ? "/attendance" : `/team/${props.employee}`
})

type Row = { label: string; value: string | null | undefined; href?: string }
const work = computed<Row[]>(() => {
	const x = e.value
	if (!x) return []
	return [
		{ label: "Employee ID", value: x.name },
		{ label: "Designation", value: titleCase(x.designation) },
		{ label: "Department", value: x.department?.replace(/ - BBA$/, "") },
		{ label: "Branch", value: x.branch },
		{ label: "Hierarchy role", value: x.hierarchy_title },
		{ label: "Group", value: x.hierarchy_group },
		{ label: "Employment type", value: x.employment_type },
		{ label: "Grade", value: x.grade },
		{ label: "Date of joining", value: x.date_of_joining ? formatDate(x.date_of_joining, { year: true }) : null },
		{ label: "Company", value: x.company },
	].filter((r) => r.value)
})
const contact = computed<Row[]>(() => {
	const x = e.value
	if (!x) return []
	return [
		{ label: "Mobile", value: x.cell_number, href: x.cell_number ? `tel:${x.cell_number}` : undefined },
		{ label: "Company email", value: x.company_email, href: x.company_email ? `mailto:${x.company_email}` : undefined },
		{ label: "Personal email", value: x.personal_email, href: x.personal_email ? `mailto:${x.personal_email}` : undefined },
	].filter((r) => r.value)
})
const personal = computed<Row[]>(() => {
	const x = e.value
	if (!x || !data.value?.full) return []
	const emergency = [x.person_to_be_contacted, x.relation ? `(${x.relation})` : null].filter(Boolean).join(" ")
	return [
		{ label: "Gender", value: x.gender },
		{ label: "Date of birth", value: x.date_of_birth ? formatDate(x.date_of_birth, { year: true }) : null },
		{ label: "Blood group", value: x.blood_group },
		{ label: "Address", value: x.current_address },
		{ label: "Emergency contact", value: emergency || null },
		{ label: "Emergency phone", value: x.emergency_phone_number, href: x.emergency_phone_number ? `tel:${x.emergency_phone_number}` : undefined },
		{ label: "App login", value: data.value.is_hr ? (x.has_login ? "Linked" : "No login") : null },
	].filter((r) => r.value)
})
</script>

<template>
	<div>
		<AppBar title="Staff information" back="/directory" />

		<ErrorState v-if="error" :error="error" :retrying="loading" @retry="reload" />
		<Skeleton v-else-if="!data || !e" card :lines="8" />
		<div v-else class="lg:grid lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] lg:items-start lg:gap-6" :class="loading ? 'opacity-60' : ''">
			<div>
				<section class="relative overflow-hidden rounded-xl border border-ink-200 bg-white p-4 lg:p-6">
					<span class="absolute -left-8 -top-8 h-24 w-24 rounded-[28px] bg-brand-100" aria-hidden="true" />
					<div class="relative flex items-center gap-4">
						<Avatar :name="e.employee_name" :image="e.image" size="xl" square />
						<div class="min-w-0 flex-1">
							<p class="truncate text-lg font-semibold">{{ titleCase(e.employee_name) }}</p>
							<p class="text-[13px] text-ink-500">{{ e.name }}</p>
							<p v-if="e.designation" class="truncate text-[13px] text-ink-500">{{ titleCase(e.designation) }}</p>
						</div>
					</div>
					<div class="relative mt-4 flex flex-wrap gap-2">
						<a v-if="e.cell_number" :href="`tel:${e.cell_number}`" class="inline-flex h-10 items-center gap-1.5 rounded-full bg-brand-50 px-4 text-[14px] font-medium text-brand-500"><Phone class="h-4 w-4" />Call</a>
						<a v-if="e.company_email" :href="`mailto:${e.company_email}`" class="inline-flex h-10 items-center gap-1.5 rounded-full bg-brand-50 px-4 text-[14px] font-medium text-brand-500"><Mail class="h-4 w-4" />Email</a>
						<RouterLink v-if="attendanceLink" :to="attendanceLink" class="inline-flex h-10 items-center gap-1.5 rounded-full bg-brand-50 px-4 text-[14px] font-medium text-brand-500"><CalendarRange class="h-4 w-4" />Attendance</RouterLink>
						<RouterLink v-if="data.can_view_salary" :to="data.is_self ? '/salary' : `/hr/salary/${e.name}`" class="inline-flex h-10 items-center gap-1.5 rounded-full bg-brand-50 px-4 text-[14px] font-medium text-brand-500"><IndianRupee class="h-4 w-4" />Salary slips</RouterLink>
					</div>
				</section>

				<section class="card mt-4 p-4">
					<h2 class="mb-2 text-[13px] font-semibold uppercase tracking-wide text-ink-500">Work</h2>
					<dl class="divide-y divide-ink-100 text-[14px]">
						<div v-for="r in work" :key="r.label" class="flex justify-between gap-4 py-2"><dt class="text-ink-500">{{ r.label }}</dt><dd class="text-right font-medium">{{ r.value }}</dd></div>
					</dl>
				</section>

				<section v-if="contact.length" class="card mt-4 p-4">
					<h2 class="mb-2 text-[13px] font-semibold uppercase tracking-wide text-ink-500">Contact</h2>
					<dl class="divide-y divide-ink-100 text-[14px]">
						<div v-for="r in contact" :key="r.label" class="flex justify-between gap-4 py-2"><dt class="text-ink-500">{{ r.label }}</dt><dd class="min-w-0 break-words text-right font-medium"><a v-if="r.href" :href="r.href" class="text-brand-500">{{ r.value }}</a><template v-else>{{ r.value }}</template></dd></div>
					</dl>
				</section>
			</div>

			<div>
				<section v-if="personal.length" class="card mt-4 p-4 lg:mt-0">
					<h2 class="mb-2 text-[13px] font-semibold uppercase tracking-wide text-ink-500">Personal</h2>
					<dl class="divide-y divide-ink-100 text-[14px]">
						<div v-for="r in personal" :key="r.label" class="flex justify-between gap-4 py-2"><dt class="shrink-0 text-ink-500">{{ r.label }}</dt><dd class="min-w-0 whitespace-pre-line break-words text-right font-medium"><a v-if="r.href" :href="r.href" class="text-brand-500">{{ r.value }}</a><template v-else>{{ r.value }}</template></dd></div>
					</dl>
				</section>

				<section v-if="data.manager || data.reports.length" class="card mt-4 p-4" :class="personal.length ? '' : 'lg:mt-0'">
					<template v-if="data.manager">
						<h2 class="mb-1 text-[13px] font-semibold uppercase tracking-wide text-ink-500">Reports to</h2>
						<RouterLink :to="`/directory/${data.manager.name}`" class="flex items-center gap-3 py-2">
							<Avatar :name="data.manager.employee_name" :image="data.manager.image" size="sm" />
							<span class="min-w-0 flex-1"><span class="block truncate font-medium">{{ titleCase(data.manager.employee_name) }}</span><span class="block truncate text-[12px] text-ink-500">{{ titleCase(data.manager.designation) || "—" }}</span></span>
							<ChevronRight class="h-5 w-5 text-ink-400" />
						</RouterLink>
					</template>
					<template v-if="data.reports.length">
						<h2 class="mb-1 text-[13px] font-semibold uppercase tracking-wide text-ink-500" :class="data.manager ? 'mt-3' : ''">Team ({{ data.reports.length }})</h2>
						<RouterLink v-for="r in data.reports" :key="r.name" :to="`/directory/${r.name}`" class="flex items-center gap-3 border-b border-ink-100 py-2 last:border-b-0">
							<Avatar :name="r.employee_name" :image="r.image" size="sm" />
							<span class="min-w-0 flex-1"><span class="block truncate font-medium">{{ titleCase(r.employee_name) }}</span><span class="block truncate text-[12px] text-ink-500">{{ titleCase(r.designation) || "—" }}</span></span>
							<ChevronRight class="h-5 w-5 text-ink-400" />
						</RouterLink>
					</template>
				</section>
			</div>
		</div>
	</div>
</template>
