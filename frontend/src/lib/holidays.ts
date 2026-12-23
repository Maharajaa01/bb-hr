/** Festival icon + animation for a holiday's description (matched by keyword, case-insensitive). */
export type HolidayMotion = "bob" | "sway" | "flicker" | "wave" | "pop"
export interface HolidayIcon {
	emoji: string
	motion: HolidayMotion
}

const ICONS: [RegExp, HolidayIcon][] = [
	[/deepavali|diwali/i, { emoji: "🪔", motion: "flicker" }],
	[/karthig/i, { emoji: "🪔", motion: "flicker" }],
	[/pongal|sankranti/i, { emoji: "🌾", motion: "sway" }],
	[/christmas/i, { emoji: "🎄", motion: "sway" }],
	// before plain "new year"
	[/tamil new year|puthandu/i, { emoji: "🌸", motion: "sway" }],
	[/new year/i, { emoji: "🎆", motion: "pop" }],
	[/republic|independence/i, { emoji: "🇮🇳", motion: "wave" }],
	[/vinay|ganesh|ganapathi/i, { emoji: "🐘", motion: "bob" }],
	[/gandhi/i, { emoji: "🕊️", motion: "bob" }],
	[/ayudha|saraswathi/i, { emoji: "📚", motion: "bob" }],
	[/vijaya|dasara|dussehra/i, { emoji: "🏹", motion: "sway" }],
	[/krishna|janmashtami/i, { emoji: "🦚", motion: "sway" }],
	[/thaipoosam|murugan/i, { emoji: "🔱", motion: "bob" }],
	[/teacher/i, { emoji: "🍎", motion: "bob" }],
	[/good friday|easter/i, { emoji: "✝️", motion: "bob" }],
	[/may day|labour/i, { emoji: "🛠️", motion: "sway" }],
	[/milad|ramzan|ramadan|eid|bakrid/i, { emoji: "🌙", motion: "bob" }],
]
const DEFAULT: HolidayIcon = { emoji: "🎉", motion: "pop" }

export function holidayIcon(description: string | null | undefined): HolidayIcon {
	const text = description ?? ""
	return ICONS.find(([re]) => re.test(text))?.[1] ?? DEFAULT
}
