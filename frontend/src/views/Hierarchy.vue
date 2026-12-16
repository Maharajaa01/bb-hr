<script setup lang="ts">
import { useResizeObserver } from "@vueuse/core"
import { LocateFixed, Maximize2, Minus, Plus, Search } from "lucide-vue-next"
import { computed, nextTick, ref, watch } from "vue"

import { call } from "@/api/client"
import type { HierarchyRow } from "@/api/types"
import OrgBranch from "@/components/hierarchy/OrgBranch.vue"
import AppBar from "@/components/ui/AppBar.vue"
import Avatar from "@/components/ui/Avatar.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import ErrorState from "@/components/ui/ErrorState.vue"
import Skeleton from "@/components/ui/Skeleton.vue"
import { useResource } from "@/composables/useResource"
import { titleCase } from "@/lib/format"
import { buildOrgChart, type OrgNode } from "@/lib/hierarchy"
import { useSession } from "@/stores/session"

const session = useSession()
const me = computed(() => session.employee?.name ?? null)
const { data, error, loading, reload } = useResource((signal) => call<HierarchyRow[]>("team.get_hierarchy", {}, { signal }))
const chart = computed(() => buildOrgChart(data.value ?? []))
const meOnChart = computed(() => !!me.value && chart.value.nodes.has(me.value) && !chart.value.unplaced.some((n) => n.name === me.value))

// ---- search
const search = ref("")
const term = computed(() => search.value.trim().toLowerCase())
const isMatch = (n: OrgNode) => !!term.value && n.employee_name.toLowerCase().includes(term.value)
const matches = computed(() => (term.value ? [...chart.value.nodes.values()].filter(isMatch) : null))
watch(matches, (found) => found?.length && nextTick(() => focusOn(found[0].name)))

// ---- zoom & pan
const viewport = ref<HTMLElement | null>(null)
const canvas = ref<HTMLElement | null>(null)
const size = ref({ w: 0, h: 0 })
const zoom = ref(1)
useResizeObserver(canvas, () => {
	if (canvas.value) size.value = { w: canvas.value.offsetWidth, h: canvas.value.offsetHeight }
})
const MIN = 0.35
const MAX = 1.5
const setZoom = (z: number) => (zoom.value = Math.min(MAX, Math.max(MIN, Math.round(z * 100) / 100)))
function fit() {
	if (!viewport.value || !size.value.w) return
	setZoom(Math.min(1, (viewport.value.clientWidth - 16) / size.value.w))
}

/** Scroll the chart (never the page) so this person sits in the middle of it. */
function focusOn(emp: string | null, smooth = true, onlyIfHidden = false) {
	const vp = viewport.value
	const el = emp && vp?.querySelector<HTMLElement>(`[data-emp="${CSS.escape(emp)}"]`)
	if (!vp || !el) return
	const box = vp.getBoundingClientRect()
	const r = el.getBoundingClientRect()
	const visible = r.top >= box.top && r.bottom <= box.bottom && r.left >= box.left && r.right <= box.right
	if (onlyIfHidden && visible) return
	vp.scrollTo({
		left: vp.scrollLeft + r.left - box.left - (box.width - r.width) / 2,
		top: vp.scrollTop + r.top - box.top - (box.height - r.height) / 2,
		behavior: smooth ? "smooth" : "auto",
	})
}

// first layout: fit wide screens, keep phones readable, then bring "you" into view
let placed = false
watch(size, async (s) => {
	if (placed || !s.w || !viewport.value) return
	placed = true
	const fitZoom = (viewport.value.clientWidth - 16) / s.w
	setZoom(Math.max(fitZoom, 0.6))
	await nextTick()
	// start at the top, centred; move only if "you" would be off screen
	viewport.value.scrollLeft = (viewport.value.scrollWidth - viewport.value.clientWidth) / 2
	if (meOnChart.value) focusOn(me.value, false, true)
})

// drag to pan with a mouse; touch keeps native scrolling
let drag: { x: number; y: number; left: number; top: number } | null = null
const dragging = ref(false)
function onDown(e: PointerEvent) {
	if (e.pointerType !== "mouse" || e.button !== 0 || !viewport.value) return
	drag = { x: e.clientX, y: e.clientY, left: viewport.value.scrollLeft, top: viewport.value.scrollTop }
}
function onMove(e: PointerEvent) {
	if (!drag || !viewport.value) return
	if (!dragging.value && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 4) return
	dragging.value = true
	viewport.value.scrollLeft = drag.left - (e.clientX - drag.x)
	viewport.value.scrollTop = drag.top - (e.clientY - drag.y)
}
function onUp() {
	drag = null
	dragging.value = false
}
</script>

<template>
	<div>
		<AppBar title="Company Hierarchy" subtitle="BB Academy" />

		<div class="mb-3 flex flex-wrap items-center gap-2">
			<label class="relative block min-w-[180px] flex-1"><span class="sr-only">Find a person</span>
				<Search class="pointer-events-none absolute left-3.5 top-1/2 h-5 w-5 -translate-y-1/2 text-ink-400" />
				<input v-model="search" type="search" class="field rounded-full pl-11" placeholder="Find a person" />
			</label>
			<div class="flex items-center gap-1 rounded-full border border-ink-200 bg-white p-1">
				<button class="grid h-9 w-9 place-items-center rounded-full text-ink-600 hover:bg-ink-100 disabled:opacity-40" aria-label="Zoom out" :disabled="zoom <= MIN" @click="setZoom(zoom - 0.1)"><Minus class="h-4 w-4" /></button>
				<span class="tabular w-11 text-center text-[12px] font-medium text-ink-600">{{ Math.round(zoom * 100) }}%</span>
				<button class="grid h-9 w-9 place-items-center rounded-full text-ink-600 hover:bg-ink-100 disabled:opacity-40" aria-label="Zoom in" :disabled="zoom >= MAX" @click="setZoom(zoom + 0.1)"><Plus class="h-4 w-4" /></button>
				<button class="grid h-9 w-9 place-items-center rounded-full text-ink-600 hover:bg-ink-100" aria-label="Fit to screen" title="Fit to screen" @click="fit"><Maximize2 class="h-4 w-4" /></button>
			</div>
			<button
				v-if="meOnChart"
				class="inline-flex h-11 items-center gap-1.5 rounded-full bg-brand-500 px-4 text-[13px] font-medium text-white shadow-fab hover:bg-brand-600"
				@click="focusOn(me)"
			>
				<LocateFixed class="h-4 w-4" /> Find me
			</button>
		</div>
		<p v-if="matches" class="mb-2 text-[13px] text-ink-500">{{ matches.length }} match{{ matches.length === 1 ? "" : "es" }}</p>

		<ErrorState v-if="error" :error="error" :retrying="loading" @retry="reload" />
		<Skeleton v-else-if="!data" card :lines="10" />
		<div v-else-if="!chart.roots.length" class="card">
			<EmptyState spot="directory" :description="session.isHr ? 'Set Hierarchy Parent on Employee records to build the chart.' : 'The company chart has not been set up yet.'" />
		</div>
		<template v-else>
			<div
				ref="viewport"
				class="bb-org-viewport relative h-[calc(100dvh-230px)] min-h-[440px] overflow-auto rounded-2xl border border-ink-200 bg-ink-50"
				:class="dragging ? 'cursor-grabbing select-none' : 'cursor-grab'"
				@pointerdown="onDown"
				@pointermove="onMove"
				@pointerup="onUp"
				@pointerleave="onUp"
			>
				<!-- sized to the scaled chart so scrolling covers all of it -->
				<div class="mx-auto overflow-hidden" :style="{ width: `${size.w * zoom}px`, height: `${size.h * zoom}px` }">
					<div ref="canvas" class="bb-org w-max p-4" :style="{ transform: `scale(${zoom})`, transformOrigin: 'top left' }">
						<p class="mb-1 text-center text-[13px] font-bold uppercase tracking-[0.2em] text-ink-500">BB Academy · Company Hierarchy</p>
						<ul class="org-ul">
							<OrgBranch v-for="r in chart.roots" :key="r.name" :node="r" :me="me" :is-match="isMatch" />
						</ul>
					</div>
				</div>
			</div>

			<section v-if="session.isHr && chart.unplaced.length" class="mt-8 max-w-3xl">
				<h2 class="section-title">Not on the chart yet</h2>
				<p class="mb-3 text-[13px] text-ink-500">Set Hierarchy Parent on these Employee records to place them.</p>
				<div class="card divide-y divide-ink-100">
					<div v-for="e in chart.unplaced" :key="e.name" class="flex items-center gap-3 px-3.5 py-2.5">
						<Avatar :name="e.employee_name" :image="e.image" size="sm" />
						<div class="min-w-0 flex-1">
							<p class="truncate text-[14px] font-medium text-ink-900">{{ titleCase(e.employee_name) }}</p>
							<p class="truncate text-[12px] text-ink-500">{{ titleCase(e.designation) || "—" }} · {{ e.name }}</p>
						</div>
					</div>
				</div>
			</section>
		</template>
	</div>
</template>

<style>
/* Top-down org chart connectors. Every <li> is a card with its branches in a nested <ul>. */
.bb-org-viewport {
	background-image: radial-gradient(theme("colors.ink.200") 1px, transparent 1px);
	background-size: 18px 18px;
}
.org-ul {
	position: relative;
	display: flex;
	justify-content: center;
	padding-top: 22px;
}
.bb-org > .org-ul {
	padding-top: 12px;
}
.org-li {
	position: relative;
	display: flex;
	flex-direction: column;
	align-items: center;
	padding: 22px 8px 0;
}
/* the horizontal rail above siblings, plus a drop into each child */
.org-li::before,
.org-li::after {
	content: "";
	position: absolute;
	top: 0;
	right: 50%;
	width: 50%;
	height: 22px;
	border-top: 2px solid theme("colors.ink.300");
}
.org-li::after {
	right: auto;
	left: 50%;
	border-left: 2px solid theme("colors.ink.300");
}
.org-li:only-child {
	padding-top: 0;
}
.org-li:only-child::before,
.org-li:only-child::after {
	display: none;
}
.org-li:first-child::before,
.org-li:last-child::after {
	border: 0 none;
}
.org-li:last-child::before {
	border-right: 2px solid theme("colors.ink.300");
	border-radius: 0 10px 0 0;
}
.org-li:first-child::after {
	border-radius: 10px 0 0 0;
}
/* the line down from a parent card to the rail */
.org-li > .org-ul::before {
	content: "";
	position: absolute;
	top: 0;
	left: 50%;
	height: 22px;
	border-left: 2px solid theme("colors.ink.300");
}
</style>
