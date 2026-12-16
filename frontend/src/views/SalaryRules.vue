<script setup lang="ts">
import { AlertTriangle, CalendarX, CheckCircle2, Clock4, Coffee, LogOut, Megaphone } from "lucide-vue-next"
import type { Component } from "vue"

import AppBar from "@/components/ui/AppBar.vue"

/** Salary deduction policy issued by management (source: File 1f8fa6b05d). */
type Rule = {
	title: string
	what: string
	icon: Component
	iconTone: string
	informed: string
	uninformed: string
}

const RULES: Rule[] = [
	{
		title: "Leave",
		what: "Absent for the entire day (not reporting to work).",
		icon: CalendarX,
		iconTone: "bg-danger-soft text-danger",
		informed: "1 day salary cut",
		uninformed: "2 days salary cut (double deduction)",
	},
	{
		title: "Late Arrival",
		what: "Arriving late after the scheduled work start time.",
		icon: Clock4,
		iconTone: "bg-warning-soft text-warning-deep",
		informed: "Exact minutes late deducted (1× per-minute rate)",
		uninformed: "Double deduction for late minutes (2× per-minute rate)",
	},
	{
		title: "In-Between Break",
		what: "Leaving the office during work hours and returning later.",
		icon: Coffee,
		iconTone: "bg-lavender text-lavender-deep",
		informed: "Exact minutes away deducted (1× per-minute rate)",
		uninformed: "Double deduction for absent minutes (2× per-minute rate)",
	},
	{
		title: "Early Out",
		what: "Leaving work early before the scheduled shift ends.",
		icon: LogOut,
		iconTone: "bg-brand-50 text-brand-600",
		informed: "Exact minutes left early deducted (1× per-minute rate)",
		uninformed: "Double deduction for early minutes (2× per-minute rate)",
	},
]
</script>

<template>
	<div>
		<AppBar title="Salary Rules" subtitle="Salary deduction policy" back="/" />

		<div class="card mb-4 flex items-start gap-3 border-warning/30 bg-warning-soft p-3.5">
			<Megaphone class="mt-0.5 h-5 w-5 shrink-0 text-warning-deep" :stroke-width="1.8" />
			<p class="text-[14px] leading-snug text-ink-800">
				<span class="font-semibold">Always inform management in advance</span> to avoid the 2× penalty deduction.
			</p>
		</div>

		<div class="grid gap-3 lg:grid-cols-2">
			<article v-for="(r, i) in RULES" :key="r.title" class="card p-3.5">
				<header class="mb-3 flex items-start gap-3">
					<span class="grid h-10 w-10 shrink-0 place-items-center rounded-xl" :class="r.iconTone">
						<component :is="r.icon" class="h-5 w-5" :stroke-width="1.8" />
					</span>
					<div class="min-w-0">
						<h2 class="text-[15px] font-semibold text-ink-900">{{ i + 1 }}. {{ r.title }}</h2>
						<p class="text-[13px] leading-snug text-ink-500">{{ r.what }}</p>
					</div>
				</header>
				<div class="grid grid-cols-2 gap-2">
					<div class="rounded-xl border border-success/25 bg-success-soft p-2.5">
						<p class="mb-1 flex items-center gap-1 text-[11px] font-semibold uppercase tracking-wide text-success">
							<CheckCircle2 class="h-3.5 w-3.5" /> With information
						</p>
						<p class="text-[14px] font-semibold text-ink-900">1× deduction</p>
						<p class="text-[12px] leading-snug text-ink-600">{{ r.informed }}</p>
					</div>
					<div class="rounded-xl border border-danger/25 bg-danger-soft p-2.5">
						<p class="mb-1 flex items-center gap-1 text-[11px] font-semibold uppercase tracking-wide text-danger">
							<AlertTriangle class="h-3.5 w-3.5" /> Without information
						</p>
						<p class="text-[14px] font-semibold text-ink-900">2× penalty</p>
						<p class="text-[12px] leading-snug text-ink-600">{{ r.uninformed }}</p>
					</div>
				</div>
			</article>
		</div>

		<section class="card mt-4 p-3.5">
			<h2 class="mb-2 text-[15px] font-semibold text-ink-900">Key policy takeaway</h2>
			<ul class="space-y-1.5 text-[14px] text-ink-700">
				<li class="flex gap-2"><CheckCircle2 class="mt-0.5 h-4 w-4 shrink-0 text-success" />With prior information = 1× standard deduction</li>
				<li class="flex gap-2"><AlertTriangle class="mt-0.5 h-4 w-4 shrink-0 text-danger" />Without information / unapproved = 2× double deduction penalty</li>
			</ul>
			<p class="mt-3 text-[13px] font-medium text-ink-600">Always notify management in advance to avoid 2× salary deductions.</p>
		</section>
	</div>
</template>
