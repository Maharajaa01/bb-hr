<script setup lang="ts">
import { useEventListener, useResizeObserver } from "@vueuse/core"
import { Expand, LocateFixed, Maximize2, Minus, Plus, Search, Shrink } from "lucide-vue-next"
import { computed, nextTick, provide, ref, watch } from "vue"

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
import { buildOrgChart, GLOW_KEY, type OrgNode } from "@/lib/hierarchy"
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
watch(matches, (found) => found?.length && nextTick(() => zoomToPerson(found[0].name)))

// ---- spotlight: a pulsing glow on whoever "Find me" or search lands on
const glow = ref<string | null>(null)
provide(GLOW_KEY, glow)
let glowTimer: ReturnType<typeof setTimeout> | undefined
function spotlight(emp: string) {
	clearTimeout(glowTimer)
	glow.value = null
	// two frames so the animation restarts when the same person is found again
	requestAnimationFrame(() => requestAnimationFrame(() => {
		glow.value = emp
		glowTimer = setTimeout(() => (glow.value = null), 4200)
	}))
}

// ---- full screen: real fullscreen where the browser allows it, a fixed overlay everywhere (iPhone)
const shell = ref<HTMLElement | null>(null)
const full = ref(false)
async function toggleFull() {
	full.value = !full.value
	if (full.value) await shell.value?.requestFullscreen?.().catch(() => {})
	else if (document.fullscreenElement) await document.exitFullscreen().catch(() => {})
	// the viewport resize observer refits the chart if it was showing all of it
}
useEventListener(document, "fullscreenchange", () => {
	if (!document.fullscreenElement && full.value) full.value = false
})
useEventListener(document, "keydown", (e: KeyboardEvent) => {
	if (e.key === "Escape" && full.value && !document.fullscreenElement) full.value = false
})

// ---- zoom & pan
const viewport = ref<HTMLElement | null>(null)
const canvas = ref<HTMLElement | null>(null)
const size = ref({ w: 0, h: 0 })
const view = ref({ w: 0, h: 0 })
const zoom = ref(1)
useResizeObserver(canvas, () => {
	if (canvas.value) size.value = { w: canvas.value.offsetWidth, h: canvas.value.offsetHeight }
})
useResizeObserver(viewport, () => {
	if (viewport.value) view.value = { w: viewport.value.clientWidth, h: viewport.value.clientHeight }
})
/** The zoom that shows the whole chart, top to bottom and side to side. */
const fitZoom = computed(() => {
	const { w, h } = size.value
	if (!w || !h || !view.value.w) return 1
	return Math.min(1, (view.value.w - 24) / w, (view.value.h - 24) / h)
})
const MAX = 2
const MIN = computed(() => Math.min(0.35, Math.floor(fitZoom.value * 100) / 100))
const showingAll = computed(() => zoom.value <= fitZoom.value + 0.005)

/** Zoom, keeping the point under (ax, ay) — the viewport's middle by default — where it is. */
async function setZoom(z: number, ax?: number, ay?: number) {
	const vp = viewport.value
	const next = Math.min(MAX, Math.max(MIN.value, Math.round(z * 100) / 100))
	if (!vp || next === zoom.value) return
	const x = ax ?? vp.clientWidth / 2
	const y = ay ?? vp.clientHeight / 2
	const fx = (vp.scrollLeft + x) / vp.scrollWidth
	const fy = (vp.scrollTop + y) / vp.scrollHeight
	zoom.value = next
	await nextTick()
	vp.scrollLeft = fx * vp.scrollWidth - x
	vp.scrollTop = fy * vp.scrollHeight - y
}
/** Back to the whole chart. */
function fit() {
	zoom.value = Math.max(0.05, Math.floor(fitZoom.value * 100) / 100)
	nextTick(() => viewport.value?.scrollTo({ left: 0, top: 0 }))
}
/** Zoom in until the cards are readable, then bring this person to the middle and make them glow. */
async function zoomToPerson(emp: string | null) {
	if (!emp) return
	if (zoom.value < 1) {
		zoom.value = 1
		await nextTick()
	}
	focusOn(emp, true, false, true)
}

/** Scroll the chart (never the page) so this person sits in the middle of it. */
function focusOn(emp: string | null, smooth = true, onlyIfHidden = false, highlight = false) {
	const vp = viewport.value
	const el = emp && vp?.querySelector<HTMLElement>(`[data-emp="${CSS.escape(emp)}"]`)
	if (!vp || !el) return
	if (highlight && emp) spotlight(emp)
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

// open showing the whole chart; refit when the screen changes size (rotate, full screen) if it was showing all
let placed = false
let wasAll = true
watch(zoom, () => (wasAll = showingAll.value))
watch([size, view], () => {
	if (!size.value.w || !view.value.w) return
	if (!placed || wasAll) {
		placed = true
		fit()
	}
})

// ctrl + wheel and trackpad pinch zoom around the cursor
useEventListener(viewport, "wheel", (e: WheelEvent) => {
	if (!e.ctrlKey && !e.metaKey) return
	e.preventDefault()
	const box = viewport.value!.getBoundingClientRect()
	setZoom(zoom.value * Math.exp(-e.deltaY * 0.01), e.clientX - box.left, e.clientY - box.top)
}, { passive: false })

// two-finger pinch on phones zooms the chart, not the page; one finger still scrolls natively
let pinch: { d: number; z: number } | null = null
const fingers = (t: TouchList) => Math.hypot(t[0].clientX - t[1].clientX, t[0].clientY - t[1].clientY)
useEventListener(viewport, "touchstart", (e: TouchEvent) => {
	if (e.touches.length === 2) pinch = { d: fingers(e.touches), z: zoom.value }
}, { passive: true })
useEventListener(viewport, "touchmove", (e: TouchEvent) => {
	if (!pinch || e.touches.length !== 2) return
	e.preventDefault()
	const box = viewport.value!.getBoundingClientRect()
	const mx = (e.touches[0].clientX + e.touches[1].clientX) / 2 - box.left
	const my = (e.touches[0].clientY + e.touches[1].clientY) / 2 - box.top
	setZoom(pinch.z * (fingers(e.touches) / pinch.d), mx, my)
}, { passive: false })
useEventListener(viewport, "touchend", (e: TouchEvent) => {
	if (e.touches.length < 2) pinch = null
})
// iOS Safari's own page pinch
useEventListener(viewport, "gesturestart", (e: Event) => e.preventDefault(), { passive: false })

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

		<div ref="shell" class="bb-org-shell" :class="full ? 'fixed inset-0 z-[80] flex flex-col p-3 sm:p-4' : ''">
		<div class="mb-3 flex flex-wrap items-center gap-2">
			<label class="relative block min-w-[180px] flex-1"><span class="sr-only">Find a person</span>
				<Search class="pointer-events-none absolute left-3.5 top-1/2 h-5 w-5 -translate-y-1/2 text-ink-400" />
				<input v-model="search" type="search" class="field rounded-full pl-11" placeholder="Find a person" />
			</label>
			<div class="flex items-center gap-1 rounded-full border border-ink-200 bg-white p-1">
				<button class="grid h-9 w-9 place-items-center rounded-full text-ink-600 hover:bg-ink-100 disabled:opacity-40" aria-label="Zoom out" :disabled="zoom <= MIN" @click="setZoom(zoom / 1.25)"><Minus class="h-4 w-4" /></button>
				<span class="tabular w-11 text-center text-[12px] font-medium text-ink-600">{{ Math.round(zoom * 100) }}%</span>
				<button class="grid h-9 w-9 place-items-center rounded-full text-ink-600 hover:bg-ink-100 disabled:opacity-40" aria-label="Zoom in" :disabled="zoom >= MAX" @click="setZoom(zoom * 1.25)"><Plus class="h-4 w-4" /></button>
				<button class="grid h-9 w-9 place-items-center rounded-full text-ink-600 hover:bg-ink-100" aria-label="Show whole chart" title="Show whole chart" @click="fit"><Maximize2 class="h-4 w-4" /></button>
				<button class="grid h-9 w-9 place-items-center rounded-full text-ink-600 hover:bg-ink-100" :aria-label="full ? 'Exit full screen' : 'Full screen'" :title="full ? 'Exit full screen' : 'Full screen'" @click="toggleFull">
					<Shrink v-if="full" class="h-4 w-4" /><Expand v-else class="h-4 w-4" />
				</button>
			</div>
			<button
				v-if="meOnChart"
				class="inline-flex h-11 items-center gap-1.5 rounded-full bg-brand-500 px-4 text-[13px] font-medium text-white shadow-fab hover:bg-brand-600"
				@click="zoomToPerson(me)"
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
			<div class="relative" :class="full ? 'min-h-0 flex-1' : 'h-[calc(100dvh-230px)] min-h-[440px]'">
			<div
				ref="viewport"
				class="bb-org-viewport absolute inset-0 flex overflow-auto rounded-2xl border border-white/70 shadow-lift"
				:class="dragging ? 'cursor-grabbing select-none' : 'cursor-grab'"
				@pointerdown="onDown"
				@pointermove="onMove"
				@pointerup="onUp"
				@pointerleave="onUp"
			>
				<!-- sized to the scaled chart so scrolling covers all of it -->
				<div class="m-auto shrink-0 overflow-hidden" :style="{ width: `${size.w * zoom}px`, height: `${size.h * zoom}px` }">
					<div ref="canvas" class="bb-org w-max p-4" :style="{ transform: `scale(${zoom})`, transformOrigin: 'top left' }">
						<p class="org-heading mb-1 text-center text-[13px] font-bold uppercase tracking-[0.2em]">BB Academy · Company Hierarchy</p>
						<ul class="org-ul">
							<OrgBranch v-for="r in chart.roots" :key="r.name" :node="r" :me="me" :is-match="isMatch" />
						</ul>
					</div>
				</div>
			</div>
			<!-- zoomed in: one tap back to the whole chart -->
			<button
				v-if="!showingAll"
				class="absolute bottom-3 right-3 inline-flex h-10 items-center gap-1.5 rounded-full bg-ink-900/85 px-4 text-[13px] font-medium text-white shadow-lift backdrop-blur hover:bg-ink-900"
				@click="fit"
			>
				<Maximize2 class="h-4 w-4" /> Show whole chart
			</button>
			<p v-else class="pointer-events-none absolute bottom-2 left-1/2 -translate-x-1/2 whitespace-nowrap rounded-full bg-white/80 px-3 py-1 text-[11px] text-ink-500 shadow-card">
				Pinch or use + to zoom in · drag to move
			</p>
			</div>
		</template>
		</div>

		<template v-if="data && chart.roots.length">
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
.bb-org-shell.fixed {
	background: linear-gradient(135deg, #eaf5ff 0%, #f1edff 50%, #fff4e6 100%);
}
.bb-org-viewport {
	background:
		radial-gradient(rgba(91, 91, 214, 0.16) 1px, transparent 1px) 0 0 / 18px 18px,
		radial-gradient(60% 50% at 0% 0%, rgba(4, 142, 255, 0.22), transparent 70%),
		radial-gradient(50% 45% at 100% 0%, rgba(124, 92, 255, 0.2), transparent 70%),
		radial-gradient(55% 50% at 100% 100%, rgba(245, 158, 11, 0.18), transparent 70%),
		radial-gradient(55% 50% at 0% 100%, rgba(236, 72, 153, 0.14), transparent 70%),
		linear-gradient(160deg, #f4f9ff 0%, #f6f3ff 55%, #fff8ef 100%);
}
.org-heading {
	background: linear-gradient(90deg, #048eff, #7c5cff, #ec4899);
	-webkit-background-clip: text;
	background-clip: text;
	color: transparent;
}
/* each card is tinted with its level colour (--c, set in OrgBranch) */
.org-card {
	background: linear-gradient(180deg, color-mix(in srgb, var(--c) 13%, white) 0%, #fff 60%);
}
.org-card:not([class*="ring-4"]) {
	border-color: color-mix(in srgb, var(--c) 35%, white);
}
.org-group {
	border-color: color-mix(in srgb, var(--c) 35%, white);
}
.org-group-head {
	background: color-mix(in srgb, var(--c) 14%, white);
	color: var(--c);
}
/* spotlight from "Find me" / search: strong halo + expanding rings */
@keyframes org-glow {
	0% { box-shadow: 0 0 0 0 color-mix(in srgb, var(--g) 70%, transparent), 0 0 34px 8px color-mix(in srgb, var(--g) 55%, transparent); }
	70% { box-shadow: 0 0 0 22px color-mix(in srgb, var(--g) 0%, transparent), 0 0 34px 8px color-mix(in srgb, var(--g) 55%, transparent); }
	100% { box-shadow: 0 0 0 0 color-mix(in srgb, var(--g) 0%, transparent), 0 0 34px 8px color-mix(in srgb, var(--g) 55%, transparent); }
}
@keyframes org-pop {
	0%, 100% { transform: scale(1); }
	15% { transform: scale(1.09); }
	30% { transform: scale(1.02); }
}
.org-glow {
	z-index: 5;
	border-color: var(--g) !important;
	animation: org-glow 1.2s ease-out 3, org-pop 1.2s ease-out 1;
}
.org-glow-row {
	z-index: 5;
	animation: org-glow 1.2s ease-out 3;
	background-color: color-mix(in srgb, var(--g) 18%, white) !important;
}
@media (prefers-reduced-motion: reduce) {
	.org-glow, .org-glow-row { animation: none; box-shadow: 0 0 30px 8px color-mix(in srgb, var(--g) 55%, transparent); }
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
	border-top: 2px solid var(--c, theme("colors.ink.300"));
}
.org-li::after {
	right: auto;
	left: 50%;
	border-left: 2px solid var(--c, theme("colors.ink.300"));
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
	border-right: 2px solid var(--c, theme("colors.ink.300"));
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
	border-left: 2px solid var(--c, theme("colors.ink.300"));
}
</style>
