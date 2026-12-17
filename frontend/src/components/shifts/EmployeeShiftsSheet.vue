<script setup lang="ts">
import { CalendarClock, Plus, UserX } from "lucide-vue-next"
import { computed } from "vue"

import type { PlannerEmployee, PlannerShift } from "@/api/types"
import AppButton from "@/components/ui/AppButton.vue"
import Avatar from "@/components/ui/Avatar.vue"
import Sheet from "@/components/ui/Sheet.vue"
import { titleCase } from "@/lib/format"
import { periodOf, span, time12 } from "@/lib/shifts"

import DayTimeline from "./DayTimeline.vue"
import ShiftList from "./ShiftList.vue"
import WorkDays from "./WorkDays.vue"

/** Everything one employee is allocated: today's shifts on a day bar, then each shift as a card. */
const props = defineProps<{ employee: PlannerEmployee | null; today: string }>()
const emit = defineEmits<{ edit: [shift: PlannerShift]; add: [] }>()
const open = defineModel<boolean>({ required: true })

const current = computed(() => (props.employee?.shifts ?? []).filter((s) => s.from_date <= props.today))
const upcoming = computed(() => (props.employee?.shifts ?? []).filter((s) => s.from_date > props.today))

function hours(mins: number) {
	const h = Math.floor(mins / 60)
	const m = mins % 60
	return [h ? `${h} h` : "", m ? `${m} m` : ""].filter(Boolean).join(" ") || "0 m"
}
const minutesOf = (s: PlannerShift) => span(s.start, s.end)[1] - span(s.start, s.end)[0]
const dailyTotal = computed(() => hours(current.value.reduce((t, s) => t + minutesOf(s), 0)))

/** full name: a first-word short form breaks on initial-first names like "A Navya" -> "A" */
const first = computed(() => titleCase(props.employee?.employee_name ?? ""))
</script>

<template>
	<Sheet v-model="open" :title="employee ? `${first}'s shifts` : 'Shifts'" size="lg">
		<div v-if="employee" class="space-y-5">
			<div class="flex items-center gap-3 rounded-2xl bg-brand-50 p-3">
				<Avatar :name="employee.employee_name" :image="employee.image" size="lg" />
				<div class="min-w-0 flex-1">
					<p class="truncate font-semibold">{{ titleCase(employee.employee_name) }}</p>
					<p class="truncate text-[13px] text-ink-600">{{ titleCase(employee.designation) || employee.name }}<template v-if="employee.department"> · {{ employee.department.replace(/ - BBA$/, "") }}</template></p>
					<div v-if="current.length" class="mt-1.5 flex flex-wrap gap-1.5">
						<span v-for="s in current" :key="s.assignment" class="inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[12px] font-medium" :class="periodOf(s.start).chip">
							<component :is="periodOf(s.start).icon" class="h-3.5 w-3.5" />
							{{ periodOf(s.start).label }} · {{ time12(s.start) }} – {{ time12(s.end) }}
						</span>
					</div>
				</div>
				<div v-if="current.length" class="shrink-0 text-right">
					<p class="tabular text-lg font-bold leading-tight text-brand-700">{{ dailyTotal }}</p>
					<p class="text-[11px] text-ink-500">a day</p>
				</div>
			</div>

			<section v-if="employee.work_days">
				<p class="label">Working days</p>
				<WorkDays :days="employee.work_days" />
			</section>

			<template v-if="employee.shifts.length">
				<section v-if="current.length">
					<p class="label">Today · {{ current.length }} {{ current.length === 1 ? "shift" : "shifts" }}</p>
					<div class="rounded-2xl bg-ink-50 p-3"><DayTimeline :items="current.map((s) => ({ start: s.start, end: s.end, sessions: s.sessions, label: s.shift_type }))" scale height="md" /></div>
				</section>

				<section v-for="g in [{ k: 'now', l: 'Allocated shifts', items: current }, { k: 'next', l: 'Starting later', items: upcoming }].filter((x) => x.items.length)" :key="g.k">
					<p class="label">{{ g.l }}</p>
					<ShiftList :shifts="g.items" :today="today" editable @edit="(s) => emit('edit', s)" />
				</section>
			</template>
			<div v-else class="flex flex-col items-center gap-2 rounded-2xl border border-dashed border-danger/40 bg-danger-soft/40 p-6 text-center">
				<UserX class="h-8 w-8 text-danger" />
				<p class="font-semibold text-danger-dark">No shift allocated</p>
				<p class="text-[13px] text-ink-600">{{ first }} has no current or upcoming shift.</p>
			</div>

			<AppButton block @click="emit('add')"><Plus class="h-5 w-5" /> Add a shift for {{ first }}</AppButton>
			<p v-if="employee.shifts.length" class="flex items-center justify-center gap-1.5 text-[12px] text-ink-500"><CalendarClock class="h-3.5 w-3.5" /> Shifts that have already ended are not shown.</p>
		</div>
	</Sheet>
</template>
