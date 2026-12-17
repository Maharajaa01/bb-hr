import { onBeforeUnmount, watch, type WatchSource } from "vue"

/**
 * Locks page scrolling while `source` is true. Shared by every sheet, drawer and
 * overlay: a counter keeps the page locked until the last one closes, and the lock
 * is released when the component unmounts (back button, route change) even if it
 * was never closed - otherwise the page stayed frozen until a reload.
 */
let holders = 0

function apply() {
	document.body.style.overflow = holders > 0 ? "hidden" : ""
}

export function useScrollLock(source: WatchSource<boolean>) {
	let held = false
	const set = (on: boolean) => {
		if (on === held) return
		held = on
		holders = Math.max(0, holders + (on ? 1 : -1))
		apply()
	}
	watch(source, (v) => set(!!v), { immediate: true })
	onBeforeUnmount(() => set(false))
}
