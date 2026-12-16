import { computed } from "vue"

import { NAV, type NavItem } from "@/layouts/navigation"
import { useSession } from "@/stores/session"

export function useNav() {
	const session = useSession()
	function allowed(item: NavItem) {
		if (item.access === "employee") return session.isEmployee
		if (item.access === "staff") return session.isEmployee || session.isHr
		if (item.access === "team") return session.hasTeamAccess
		if (item.access === "hr") return session.isHr
		if (item.access === "report") return session.canViewCheckinReport
		return true
	}
	const items = computed(() => NAV.filter(allowed))
	/** "+" action sheet: the quick actions this user can take. */
	const actions = computed(() => items.value.filter((i) => ["/check-in", "/check-in-report", "/permissions", "/approvals", "/attendance", "/holidays", "/team", "/hr"].includes(i.to)).slice(0, 5))
	return { items, actions, allowed }
}
