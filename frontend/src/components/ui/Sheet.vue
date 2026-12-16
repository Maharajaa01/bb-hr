<script setup lang="ts">
import { X } from "lucide-vue-next"
import { watch } from "vue"

withDefaults(defineProps<{ title: string; size?: "md" | "lg" }>(), { size: "md" })
const open = defineModel<boolean>({ required: true })

watch(open, (v) => {
	document.body.style.overflow = v ? "hidden" : ""
})
function onKey(e: KeyboardEvent) {
	if (e.key === "Escape") open.value = false
}
</script>

<template>
	<Teleport to="body">
		<Transition name="fade">
			<div v-if="open" class="fixed inset-0 z-40 flex items-end justify-center bg-ink-950/50 sm:items-center" @click.self="open = false" @keydown="onKey">
				<div class="max-h-[85vh] w-full overflow-y-auto overscroll-contain rounded-t-3xl bg-white p-4 pb-[max(1rem,env(safe-area-inset-bottom))] shadow-lift supports-[height:100dvh]:max-h-[85dvh] xs:p-5 xs:pb-[max(1.25rem,env(safe-area-inset-bottom))] sm:rounded-3xl" :class="size === 'lg' ? 'sm:max-w-xl' : 'sm:max-w-md'" role="dialog" aria-modal="true" :aria-label="title">
					<div class="mb-4 flex items-start justify-between gap-3">
						<h2 class="min-w-0 break-words pt-1 text-lg font-bold leading-snug">{{ title }}</h2>
						<button type="button" class="grid h-9 w-9 shrink-0 place-items-center rounded-xl hover:bg-ink-100" aria-label="Close" @click="open = false"><X class="h-5 w-5" /></button>
					</div>
					<slot />
				</div>
			</div>
		</Transition>
	</Teleport>
</template>
