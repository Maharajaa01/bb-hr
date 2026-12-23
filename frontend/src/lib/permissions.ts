/** Labels for leave / time permissions; the rules themselves live in api/permissions.py and utils/penalties.py. */
import type { PermissionRequest, PermissionType } from "@/api/types"
import { formatDate } from "@/lib/format"
import { time12 } from "@/lib/shifts"

export const PERMISSION_TYPES: { value: PermissionType; label: string; hint: string }[] = [
	{ value: "Leave", label: "Leave", hint: "Whole days off, or one shift of a day" },
	{ value: "Late Arrival", label: "Late", hint: "Come in after the session starts" },
	{ value: "Early Exit", label: "Early Out", hint: "Leave before the session ends" },
	{ value: "In Between", label: "In Between", hint: "Step out during a session and come back" },
]

export const PAY_RULE =
	"Ask before the time starts. Approved and informed: 1x pay for that time is cut. No permission, rejected, or asked too late: 2x."

/** "45 min" / "1 h 30 min" */
export function minutesLabel(m: number): string {
	if (!m) return "0 min"
	const h = Math.floor(m / 60)
	const r = m % 60
	return h ? `${h} h${r ? ` ${r} min` : ""}` : `${r} min`
}

/** One line saying when: "Mon, 2 Dec · 7:00 AM – 7:30 AM" or "2 Dec – 4 Dec · 3 days". */
export function whenLabel(r: PermissionRequest): string {
	if (r.permission_type === "Leave" && r.session) {
		return `${formatDate(r.from_date, { weekday: true })} · ${time12(r.from_time ?? "")} – ${time12(r.to_time ?? "")} shift (${minutesLabel(r.minutes)})`
	}
	if (r.permission_type === "Leave") {
		const range = r.to_date && r.to_date !== r.from_date ? `${formatDate(r.from_date)} – ${formatDate(r.to_date)}` : formatDate(r.from_date, { weekday: true })
		return `${range} · ${r.days} working day${r.days === 1 ? "" : "s"}`
	}
	return `${formatDate(r.from_date, { weekday: true })} · ${time12(r.from_time ?? "")} – ${time12(r.to_time ?? "")} (${minutesLabel(r.minutes)})`
}
