/** Day sessions for split-shift staff; the rules live in api/team.py (session_of, _sessions). */
import type { SessionKey, TeamSession } from "@/api/types"

export const SESSION_LABEL: Record<SessionKey, string> = { morning: "Morning", afternoon: "Afternoon", evening: "Evening" }

export const SESSION_HINT: Record<SessionKey, string> = {
	morning: "Shifts starting 4 AM – 12 PM",
	afternoon: "Shifts starting 12 PM – 4 PM",
	evening: "Shifts starting 4 PM onwards",
}

export const SESSION_STATUS: Record<TeamSession["status"], { label: string; chip: string }> = {
	present: { label: "Present", chip: "bg-emerald-50 text-emerald-800 border-emerald-200" },
	absent: { label: "Absent", chip: "bg-red-50 text-red-700 border-red-200" },
	upcoming: { label: "Yet to start", chip: "bg-ink-50 text-ink-600 border-ink-200" },
	off: { label: "Off", chip: "bg-sky-50 text-sky-800 border-sky-200" },
}

/** present in one session and absent in another, e.g. came for the morning, missed the evening */
export function isPartial(sessions: TeamSession[]): boolean {
	const seen = new Set(sessions.map((s) => s.status))
	return seen.has("present") && seen.has("absent")
}
