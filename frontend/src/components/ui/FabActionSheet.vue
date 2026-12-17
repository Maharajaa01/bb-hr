<script setup lang="ts">
import { ChevronRight } from "lucide-vue-next"

import { TONE_CLASS } from "@/components/ui/QuickLinkTile.vue"
import { useNav } from "@/composables/useNav"
import { useScrollLock } from "@/composables/useScrollLock"
import { NAV_TONES } from "@/layouts/navigation"
import { useUi } from "@/stores/ui"

const ui = useUi()
const { actions } = useNav()
useScrollLock(() => ui.fabOpen)
</script>

<template>
	<Teleport to="body">
		<Transition name="fade">
			<div v-if="ui.fabOpen" class="fixed inset-0 z-40 flex items-center justify-center bg-black/40 px-6" @click.self="ui.fabOpen = false" @keydown.esc="ui.fabOpen = false">
				<div class="w-full max-w-[340px] overflow-hidden rounded-xl bg-white shadow-lift" role="dialog" aria-modal="true" aria-label="Quick actions">
					<RouterLink v-for="a in actions" :key="a.to" :to="a.to" class="group flex items-center gap-3.5 border-b border-ink-200 px-4 py-3 last:border-b-0 hover:bg-ink-50" @click="ui.fabOpen = false">
						<span class="grid h-10 w-10 shrink-0 place-items-center rounded-xl transition" :class="TONE_CLASS[NAV_TONES[a.to] ?? 'brand']">
							<component :is="a.icon" class="h-5 w-5" :stroke-width="1.8" />
						</span>
						<span class="flex-1 text-[15px] font-medium text-ink-900">{{ a.label }}</span>
						<ChevronRight class="h-4 w-4 shrink-0 text-ink-300 transition group-hover:translate-x-0.5 group-hover:text-brand-500" />
					</RouterLink>
				</div>
			</div>
		</Transition>
	</Teleport>
</template>
