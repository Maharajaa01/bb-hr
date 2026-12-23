<script setup lang="ts">
import { AlarmClock, AlertTriangle, ArrowLeftRight, CalendarDays, CalendarX, CheckCircle2, ClipboardCheck, LogOut } from "lucide-vue-next"
import type { Component } from "vue"
import { computed } from "vue"
import { useRoute, useRouter } from "vue-router"

import AppBar from "@/components/ui/AppBar.vue"
import Segmented from "@/components/ui/Segmented.vue"

/**
 * Salary deduction policies issued by management, as two posters:
 * Staff (File f60b82834c) and Internship (File 4e239f8165).
 * The chosen policy is kept in ?type= so it survives reloads and can be linked.
 */
type PolicyKey = "staff" | "internship"
type Side = { title: string; detail: string }
type Rule = { title: string; what: string; icon: Component; head: string; iconTone: string; a: Side; b: Side }
type Takeaway = { text: string; good?: string; bad?: string; plus?: boolean; tail?: string; note?: string }
type Policy = {
	label: string
	heading: string
	notice: string
	core?: { title: string; text: string }
	rules: Rule[]
	takeawayTitle: string
	takeaways: Takeaway[]
	footer: string
}

const SECTION = [
	{ icon: CalendarX, head: "bg-[#13857C]", iconTone: "bg-[#E2F3F1] text-[#13857C]" },
	{ icon: AlarmClock, head: "bg-[#D2531C]", iconTone: "bg-[#FCE9DF] text-[#D2531C]" },
	{ icon: ArrowLeftRight, head: "bg-[#7A3FD0]", iconTone: "bg-[#EFE6FB] text-[#7A3FD0]" },
	{ icon: LogOut, head: "bg-[#2453C6]", iconTone: "bg-[#E4EBFA] text-[#2453C6]" },
]
const WHAT = [
	["Leave", "Absent for the entire day (not reporting to work)"],
	["Late Arrival", "Arriving late after scheduled work start time"],
	["In-Between Break", "Leaving the office during work hours and returning later"],
	["Early Out", "Leaving work early before scheduled shift ends"],
]
function rules(sides: [Side, Side][]): Rule[] {
	return sides.map(([a, b], i) => ({ title: WHAT[i][0], what: WHAT[i][1], ...SECTION[i], a, b }))
}

const POLICIES: Record<PolicyKey, Policy> = {
	staff: {
		label: "Staff",
		heading: "Staff Salary Rules",
		notice: "Avoid 2X Penalty Deductions",
		rules: rules([
			[{ title: "1X Deduction:", detail: "1 Day Salary Cut" }, { title: "2X Penalty:", detail: "2 Days Salary Cut (Double Deduction)" }],
			[{ title: "1X Deduction:", detail: "Exact minutes late deducted (1x per-minute rate)" }, { title: "2X Penalty:", detail: "Double deduction for late minutes (2x per-minute rate)" }],
			[{ title: "1X Deduction:", detail: "Exact minutes away deducted (1x per-minute rate)" }, { title: "2X Penalty:", detail: "Double deduction for absent minutes (2x per-minute rate)" }],
			[{ title: "1X Deduction:", detail: "Exact minutes left early deducted (1x per-minute rate)" }, { title: "2X Penalty:", detail: "Double deduction for early minutes (2x per-minute rate)" }],
		]),
		takeawayTitle: "Key Policy (Takeaway):",
		takeaways: [
			{ text: "Notification Rule: Inform management in advance to avoid 2X penalty deductions." },
			{ text: "Approved / Informed Attendance:", good: "With Information = 1X Standard Deduction", note: "1 Day Cut for Leave | Exact Per-Minute Cut for Late, In-Between & Early Out" },
			{ text: "Unapproved / Uninformed Attendance:", bad: "Without Information = 2X Double Deduction Penalty", note: "2 Days Cut for Leave | 2X Per-Minute Cut for Late, In-Between & Early Out" },
		],
		footer: "Always notify management in advance to avoid 2X salary deductions!",
	},
	internship: {
		label: "Internship",
		heading: "Internship Salary Rules",
		notice: "Avoid 2X Penalty Compensation",
		core: {
			title: "Core Rule: 31 Working Days",
			text: "Complete 31 actual working days for 1-Month Internship. Govt. & Academy holidays are excluded.",
		},
		rules: rules([
			[{ title: "1X Compensation:", detail: "Compensate 1 extra working day to complete 31 days" }, { title: "2X Penalty:", detail: "Compensate 2 extra working days per day" }],
			[{ title: "1X Time Tracking:", detail: "1 min late = 1 min added to total penalty minutes" }, { title: "2X Penalty:", detail: "1 min late = 2 mins added to total penalty minutes" }],
			[{ title: "1X Time Tracking:", detail: "1 min away = 1 min added to total penalty minutes" }, { title: "2X Penalty:", detail: "1 min away = 2 mins added to total penalty minutes" }],
			[{ title: "1X Time Tracking:", detail: "1 min early = 1 min added to total penalty minutes" }, { title: "2X Penalty:", detail: "1 min early = 2 mins added to total penalty minutes" }],
		]),
		takeawayTitle: "The 60-Minute Rule (Key Takeaway):",
		takeaways: [
			{ text: "Total Penalty Minutes (Late + In-Between + Early Out) =", good: "With Permission = 1X min", plus: true, bad: "Without Permission = 2X mins" },
			{ text: "If Total Penalty Minutes reach 60 minutes or more:", good: "Each 60 Minutes = +1 Extra Compensation Day" },
			{ text: "Internship Completion Formula:", good: "31 Working Days + Compensation Days (Each 60 Minutes = +1 Day)", tail: "to Complete Internship" },
		],
		footer: "Always notify management in advance to avoid 2X penalty compensation!",
	},
}

const OPTIONS: { value: PolicyKey; label: string }[] = [
	{ value: "staff", label: "Staff Salary Rules" },
	{ value: "internship", label: "Internship Salary Rules" },
]

const route = useRoute()
const router = useRouter()
const kind = computed<PolicyKey>({
	get: () => (route.query.type === "internship" ? "internship" : "staff"),
	set: (v) => router.replace({ query: { ...route.query, type: v } }),
})
const policy = computed(() => POLICIES[kind.value])
</script>

<template>
	<div>
		<AppBar title="Salary Rules" subtitle="Salary deduction policy" back="/" />

		<Segmented v-model="kind" :options="OPTIONS" label="Salary rules for" class="mb-4 w-full [&>button]:flex-1" />

		<!-- Poster header -->
		<header class="relative mb-3 overflow-hidden rounded-2xl bg-[#14161C] px-4 py-4 shadow-card">
			<span class="pointer-events-none absolute -right-6 top-0 h-full w-16 -skew-x-[20deg] bg-[#F5C518]" aria-hidden="true" />
			<span class="pointer-events-none absolute right-12 top-0 h-full w-3 -skew-x-[20deg] bg-[#F5C518]/70" aria-hidden="true" />
			<div class="relative flex items-center gap-3 pr-14">
				<span class="grid h-12 w-12 shrink-0 place-items-center rounded-xl border-2 border-[#F5C518] text-[18px] font-black text-[#F5C518]">BB</span>
				<div class="min-w-0">
					<h2 class="text-[20px] font-black uppercase leading-tight tracking-tight text-[#F5C518] sm:text-[24px]">{{ policy.heading }}</h2>
					<p class="text-[13px] font-medium text-white/85">Salary Deduction Policy</p>
				</div>
			</div>
		</header>

		<p class="mb-3 flex flex-wrap items-center justify-center gap-x-2 gap-y-1 rounded-xl bg-white px-3 py-2 text-center text-[13px] font-semibold text-ink-800 shadow-card">
			<span class="inline-flex items-center gap-1"><CheckCircle2 class="h-4 w-4 text-success" />Always Inform Management in Advance</span>
			<span class="text-ink-400">•</span>
			<span class="inline-flex items-center gap-1"><AlertTriangle class="h-4 w-4 text-warning-deep" />{{ policy.notice }}</span>
		</p>

		<div v-if="policy.core" class="mb-3 flex items-start gap-3 rounded-xl border border-[#E9C46A] bg-[#FFF6DA] p-3">
			<CalendarDays class="mt-0.5 h-6 w-6 shrink-0 text-[#B7791F]" :stroke-width="1.8" />
			<p class="text-[13.5px] leading-snug text-ink-800">
				<span class="font-bold uppercase text-[#14161C]">{{ policy.core.title }}</span> — {{ policy.core.text }}
			</p>
		</div>

		<div class="grid gap-3 lg:grid-cols-2">
			<article v-for="(r, i) in policy.rules" :key="r.title" class="overflow-hidden rounded-2xl bg-white shadow-card">
				<h3 class="px-3.5 py-2 text-[16px] font-extrabold uppercase tracking-wide text-white" :class="r.head">{{ i + 1 }}. {{ r.title }}</h3>
				<div class="flex gap-3 p-3">
					<span class="hidden h-14 w-14 shrink-0 place-items-center rounded-2xl xs:grid" :class="r.iconTone">
						<component :is="r.icon" class="h-7 w-7" :stroke-width="1.7" />
					</span>
					<div class="min-w-0 flex-1">
						<p class="mb-2 text-[13.5px] leading-snug text-ink-800">{{ r.what }}</p>
						<div class="grid grid-cols-1 gap-2 min-[400px]:grid-cols-2">
							<div class="overflow-hidden rounded-lg border border-[#13857C]/40 bg-[#EEF8F6]">
								<p class="flex items-center gap-1.5 bg-[#13857C] px-2 py-1 text-[11.5px] font-bold uppercase text-white">
									<span class="grid h-4 w-4 place-items-center rounded-full bg-white text-[10px] font-black text-[#13857C]">A</span>With Information
								</p>
								<div class="px-2.5 py-2">
									<p class="text-[13.5px] font-bold text-ink-900">{{ r.a.title }}</p>
									<p class="text-[12.5px] leading-snug text-ink-700">{{ r.a.detail }}</p>
								</div>
							</div>
							<div class="overflow-hidden rounded-lg border border-danger/40 bg-[#FDF0F0]">
								<p class="flex items-center gap-1.5 bg-danger px-2 py-1 text-[11.5px] font-bold uppercase text-white">
									<span class="grid h-4 w-4 place-items-center rounded-full bg-white text-[10px] font-black text-danger">B</span>Without Information
									<AlertTriangle class="ml-auto h-3.5 w-3.5" />
								</p>
								<div class="px-2.5 py-2">
									<p class="text-[13.5px] font-bold text-ink-900">{{ r.b.title }}</p>
									<p class="text-[12.5px] leading-snug text-ink-700">{{ r.b.detail }}</p>
								</div>
							</div>
						</div>
					</div>
				</div>
			</article>
		</div>

		<!-- Takeaway -->
		<section class="mt-3 rounded-2xl border-2 border-[#F5C518] bg-[#14161C] p-3.5 text-white shadow-card">
			<h2 class="mb-2 flex items-center gap-2 text-[16px] font-extrabold uppercase text-[#F5C518]">
				<ClipboardCheck class="h-5 w-5" :stroke-width="2" />{{ policy.takeawayTitle }}
			</h2>
			<ol class="space-y-2 text-[13px] leading-snug text-white/90">
				<li v-for="(t, i) in policy.takeaways" :key="i" class="flex gap-2">
					<span class="font-bold text-[#F5C518]">{{ i + 1 }}.</span>
					<div class="min-w-0">
						<span class="font-semibold">{{ t.text }}</span>
						<span v-if="t.good" class="ml-1 inline rounded bg-[#13857C] px-1.5 py-0.5 text-[12px] font-semibold text-white [box-decoration-break:clone]">{{ t.good }}</span>
						<span v-if="t.plus" class="mx-1 font-bold">+</span>
						<span v-if="t.bad" class="ml-1 inline rounded bg-danger px-1.5 py-0.5 text-[12px] font-semibold text-white [box-decoration-break:clone]">{{ t.bad }}</span>
						<span v-if="t.tail" class="ml-1">{{ t.tail }}</span>
						<p v-if="t.note" class="mt-1 text-[12px] text-white/70">• {{ t.note }}</p>
					</div>
				</li>
			</ol>
			<p class="mt-3 flex items-start gap-1.5 rounded-lg bg-white/5 px-2.5 py-1.5 text-[12.5px] font-semibold text-[#F5C518]">
				<AlertTriangle class="mt-0.5 h-4 w-4 shrink-0" />{{ policy.footer }}
			</p>
		</section>
	</div>
</template>
