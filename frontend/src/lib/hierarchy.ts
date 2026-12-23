import type { HierarchyRow } from "@/api/types"

export interface OrgNode extends HierarchyRow {
	children: OrgNode[]
	/** What hangs below this card on the chart: single people and group boxes, in chart order. */
	branches: OrgBranch[]
	/** Everyone below this node, at any depth. */
	total: number
}
export type OrgBranch = { kind: "person"; key: string; node: OrgNode } | { kind: "group"; key: string; label: string; members: OrgNode[] }

const rank = (n: OrgNode) => n.sort_order ?? Number.MAX_SAFE_INTEGER
const byChart = (a: OrgNode, b: OrgNode) => rank(a) - rank(b) || a.employee_name.localeCompare(b.employee_name)

function branchesOf(n: OrgNode): OrgBranch[] {
	const out: (OrgBranch & { at: number })[] = []
	const groups = new Map<string, OrgNode[]>()
	for (const c of n.children) {
		// someone with their own reports keeps a card, so their branch stays visible
		if (!c.group_name || c.children.length) out.push({ kind: "person", key: c.name, node: c, at: rank(c) })
		else groups.set(c.group_name, [...(groups.get(c.group_name) ?? []), c])
	}
	for (const [label, members] of groups) out.push({ kind: "group", key: `${n.name}::${label}`, label, members, at: rank(members[0]) })
	return out.sort((a, b) => a.at - b.at)
}

/** Builds the chart forest from the API rows. Anyone caught in a parent loop becomes a root. */
export function buildOrgChart(rows: HierarchyRow[]) {
	const nodes = new Map<string, OrgNode>(rows.map((r) => [r.name, { ...r, children: [], branches: [], total: 0 }]))
	const roots: OrgNode[] = []
	for (const n of nodes.values()) {
		const parent = n.parent ? nodes.get(n.parent) : undefined
		;(parent ? parent.children : roots).push(n)
	}
	const seen = new Set<string>()
	const walk = (n: OrgNode): number => {
		seen.add(n.name)
		n.children.sort(byChart)
		n.total = n.children.reduce((sum, c) => sum + 1 + walk(c), 0)
		n.branches = branchesOf(n)
		return n.total
	}
	roots.forEach(walk)
	for (const n of nodes.values()) {
		if (seen.has(n.name)) continue
		n.children = n.children.filter((c) => !seen.has(c.name))
		roots.push(n)
		walk(n)
	}
	roots.sort((a, b) => b.total - a.total || byChart(a, b))
	// not placed yet: no parent, nobody under them, no chart position
	const placed = roots.filter((r) => r.total > 0 || r.sort_order != null)
	const unplaced = roots.filter((r) => !placed.includes(r)).sort((a, b) => a.employee_name.localeCompare(b.employee_name))
	return { roots: placed, unplaced, nodes }
}

/** One accent per chart level (top → down), cycling: blue, violet, teal, amber, pink, green. */
export const LEVEL_COLORS = ["#048EFF", "#7C5CFF", "#0EA5A4", "#F59E0B", "#EC4899", "#22A35A"]
export const levelColor = (depth: number) => LEVEL_COLORS[depth % LEVEL_COLORS.length]

/** Who is glowing right now ("Find me" / search jump); provided by Hierarchy.vue. */
export const GLOW_KEY = Symbol("org-glow") as import("vue").InjectionKey<import("vue").Ref<string | null>>
