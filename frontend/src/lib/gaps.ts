/** Late arrival / early exit / away-in-between time per day; the rules live in utils/penalties.py. */
import type { GapKind } from "@/api/types"

export const GAP_KINDS: GapKind[] = ["late", "early", "between"]

export const GAP_META: Record<GapKind, { label: string; chip: string; dot: string; tile: string; tileOn: string; num: string }> = {
	late: { label: "Late", chip: "bg-amber-50 text-amber-800 border-amber-300", dot: "bg-amber-500", tile: "border-amber-200 bg-white hover:bg-amber-50", tileOn: "border-amber-500 bg-amber-50 ring-1 ring-amber-500", num: "text-amber-700" },
	early: { label: "Early Exit", chip: "bg-rose-50 text-rose-800 border-rose-300", dot: "bg-rose-500", tile: "border-rose-200 bg-white hover:bg-rose-50", tileOn: "border-rose-500 bg-rose-50 ring-1 ring-rose-500", num: "text-rose-700" },
	between: { label: "In Between", chip: "bg-violet-50 text-violet-800 border-violet-300", dot: "bg-violet-500", tile: "border-violet-200 bg-white hover:bg-violet-50", tileOn: "border-violet-500 bg-violet-50 ring-1 ring-violet-500", num: "text-violet-700" },
}

export function minutesLabel(m: number) {
	return m >= 60 ? `${Math.floor(m / 60)}h${m % 60 ? ` ${m % 60}m` : ""}` : `${m}m`
}
