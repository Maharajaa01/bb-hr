<script setup lang="ts">
import { useDebounceFn } from "@vueuse/core"
import { CalendarRange, IndianRupee, Mail, Phone, Search } from "lucide-vue-next"
import { ref, watch } from "vue"
import { RouterLink } from "vue-router"

import { call } from "@/api/client"
import type { Directory, DirectoryRow } from "@/api/types"
import AppBar from "@/components/ui/AppBar.vue"
import Avatar from "@/components/ui/Avatar.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import Pagination from "@/components/ui/Pagination.vue"
import Skeleton from "@/components/ui/Skeleton.vue"
import { useResource } from "@/composables/useResource"
import { titleCase } from "@/lib/format"
import { useSession } from "@/stores/session"

const session = useSession()
/** Where this row's attendance opens, if the viewer may see it at all. */
function attendanceLink(e: DirectoryRow) {
	if (!e.can_view_attendance) return null
	return e.name === session.employee?.name ? "/attendance" : `/team/${e.name}`
}

const search = ref("")
const department = ref("")
const page = ref(1)
const pageLength = 30

const departments = useResource((signal) => call<string[]>("team.get_directory_departments", {}, { signal }))
const { data, error, loading, reload } = useResource((signal) =>
	call<Directory>("team.get_directory", { search: search.value, department: department.value, page: page.value, page_length: pageLength }, { signal }),
)
const debounced = useDebounceFn(() => (page.value === 1 ? reload() : (page.value = 1)), 300)
watch(search, debounced)
watch(department, () => (page.value === 1 ? reload() : (page.value = 1)))
watch(page, () => reload())
</script>

<template>
	<div>
		<AppBar title="Directory" :subtitle="data ? `${data.total} active employees` : undefined" />
		<div class="lg:mb-4 lg:grid lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)] lg:gap-3">
		<label class="relative mb-2 block lg:mb-0"><span class="sr-only">Search</span>
			<Search class="pointer-events-none absolute left-3.5 top-1/2 h-5 w-5 -translate-y-1/2 text-ink-400" />
			<input v-model="search" type="search" class="field rounded-full pl-11" placeholder="Search name, ID or designation" />
		</label>
		<label v-if="departments.data.value?.length" class="mb-3 block lg:mb-0"><span class="sr-only">Department</span>
			<select v-model="department" class="field"><option value="">All departments</option><option v-for="d in departments.data.value" :key="d" :value="d">{{ d }}</option></select>
		</label>
		</div>

		<ErrorState v-if="error" :error="error" :retrying="loading" @retry="reload" />
		<Skeleton v-else-if="!data" card :lines="8" />
		<template v-else>
			<div class="divide-y divide-ink-200 border-y border-ink-200 lg:grid lg:grid-cols-2 lg:gap-3 lg:divide-y-0 lg:border-0 xl:grid-cols-3" :class="loading ? 'opacity-60' : ''">
				<div v-for="e in data.rows" :key="e.name" class="flex items-center gap-3 py-3 lg:card lg:px-3.5 lg:transition lg:hover:border-brand-300">
					<RouterLink :to="`/directory/${e.name}`" tabindex="-1" aria-hidden="true"><Avatar :name="e.employee_name" :image="e.image" /></RouterLink>
					<div class="min-w-0 flex-1">
						<RouterLink :to="`/directory/${e.name}`" class="block">
							<p class="truncate font-medium">{{ titleCase(e.employee_name) }}</p>
							<p class="truncate text-[13px] text-ink-500">{{ titleCase(e.designation) || "—" }} · {{ e.name }}</p>
							<p v-if="e.department" class="truncate text-[12px] text-ink-400">{{ e.department }}</p>
						</RouterLink>
						<p v-if="data.is_hr || data.can_view_salaries" class="mt-0.5 flex items-center gap-2 text-[12px]">
							<span v-if="data.is_hr && !e.has_login" class="text-warning-deep">No login</span>
							<RouterLink v-if="data.can_view_salaries" :to="`/hr/salary/${e.name}`" class="inline-flex items-center gap-0.5 text-brand-500"><IndianRupee class="h-3 w-3" />Salary slips</RouterLink>
						</p>
					</div>
					<div class="flex shrink-0 gap-1.5">
						<a v-if="e.cell_number" :href="`tel:${e.cell_number}`" class="grid h-10 w-10 place-items-center rounded-full bg-brand-50 text-brand-500" :aria-label="`Call ${e.employee_name}`"><Phone class="h-[18px] w-[18px]" /></a>
						<a v-if="e.company_email" :href="`mailto:${e.company_email}`" class="grid h-10 w-10 place-items-center rounded-full bg-brand-50 text-brand-500" :aria-label="`Email ${e.employee_name}`"><Mail class="h-[18px] w-[18px]" /></a>
						<RouterLink v-if="attendanceLink(e) && !e.company_email" :to="attendanceLink(e)!" class="grid h-10 w-10 place-items-center rounded-full bg-brand-50 text-brand-500" :aria-label="`Attendance of ${e.employee_name}`"><CalendarRange class="h-[18px] w-[18px]" /></RouterLink>
					</div>
				</div>
			</div>
			<div v-if="!data.rows.length" class="card"><EmptyState spot="directory" :description="search ? 'Try another name or ID.' : 'No employees found.'" /></div>
			<Pagination v-model="page" :total="data.total" :page-length="pageLength" />
		</template>
	</div>
</template>
