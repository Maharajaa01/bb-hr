/**
 * BB HRMS service worker.
 *
 * Source of truth: frontend/sw-template.js. Built into bb_academy_hrms/www/bbhr_sw.js
 * by frontend/scripts/make-page.mjs, which stamps CACHE_VERSION and the PRECACHE
 * list on every build - never edit www/bbhr_sw.js by hand.
 *
 * Rules, most important first:
 *   1. HR data is never cached. /api/, /private/, /files/ and anything that is not
 *      a static build asset goes straight to the network, untouched. Salary slips,
 *      attendance and check-in calls therefore cannot be served stale or offline.
 *   2. Pages under /bbhr/ are network-only. Offline, a small built-in notice is
 *      shown instead of a cached page (the rendered page carries a session token).
 *   3. Hashed build assets are precached and served cache-first - their names
 *      change whenever their content does.
 *   4. A new worker waits until the page asks it to take over (Update banner),
 *      so a half-finished check-in is never interrupted by a reload.
 */

const CACHE_VERSION = "1797417646614"
const PRECACHE = [
	"/assets/bb_academy_hrms/bbhr/assets/AppBar.vue_vue_type_script_setup_true_lang.7NXH_Rp1.js",
	"/assets/bb_academy_hrms/bbhr/assets/AppButton.vue_vue_type_script_setup_true_lang.1BB1XxQP.js",
	"/assets/bb_academy_hrms/bbhr/assets/AppShell.BfbDo38O.js",
	"/assets/bb_academy_hrms/bbhr/assets/Approvals.DmmRJZob.js",
	"/assets/bb_academy_hrms/bbhr/assets/AttendanceCalendar.vue_vue_type_script_setup_true_lang.CEynmKm1.js",
	"/assets/bb_academy_hrms/bbhr/assets/AttendanceHistory.BuA_BvMg.js",
	"/assets/bb_academy_hrms/bbhr/assets/Avatar.vue_vue_type_script_setup_true_lang.DjsTdFHI.js",
	"/assets/bb_academy_hrms/bbhr/assets/BrandLogo.C9_p6i89.js",
	"/assets/bb_academy_hrms/bbhr/assets/CheckIn.DydyY_98.js",
	"/assets/bb_academy_hrms/bbhr/assets/CheckinReport.BtPnwSwp.js",
	"/assets/bb_academy_hrms/bbhr/assets/Dashboard.BmKtvWuo.js",
	"/assets/bb_academy_hrms/bbhr/assets/Directory.D5ublidF.js",
	"/assets/bb_academy_hrms/bbhr/assets/EmptyState.vue_vue_type_script_setup_true_lang.BW9_eG3A.js",
	"/assets/bb_academy_hrms/bbhr/assets/ErrorState.vue_vue_type_script_setup_true_lang.BdHm4hlT.js",
	"/assets/bb_academy_hrms/bbhr/assets/Forbidden.BOG17Td7.js",
	"/assets/bb_academy_hrms/bbhr/assets/Hierarchy.CGsFJr5e.css",
	"/assets/bb_academy_hrms/bbhr/assets/Hierarchy.jZ7R0k53.js",
	"/assets/bb_academy_hrms/bbhr/assets/Holidays.C9LmJLWu.js",
	"/assets/bb_academy_hrms/bbhr/assets/HrDashboard.BFi5IwWz.js",
	"/assets/bb_academy_hrms/bbhr/assets/IconButton.vue_vue_type_script_setup_true_lang.h3ll6EaC.js",
	"/assets/bb_academy_hrms/bbhr/assets/LogTable.vue_vue_type_script_setup_true_lang.UgP10_ZK.js",
	"/assets/bb_academy_hrms/bbhr/assets/Login.B4FZDR-2.js",
	"/assets/bb_academy_hrms/bbhr/assets/NoEmployee.RlQtFcxN.js",
	"/assets/bb_academy_hrms/bbhr/assets/NotFound.CY2SjH9q.js",
	"/assets/bb_academy_hrms/bbhr/assets/Pagination.vue_vue_type_script_setup_true_lang.Y8BX8GOA.js",
	"/assets/bb_academy_hrms/bbhr/assets/Permissions.0lMsB__N.js",
	"/assets/bb_academy_hrms/bbhr/assets/Profile.CDGhotiu.js",
	"/assets/bb_academy_hrms/bbhr/assets/RequestCard.vue_vue_type_script_setup_true_lang.f5WZ7kXH.js",
	"/assets/bb_academy_hrms/bbhr/assets/SalaryRules.xi7Sl1be.js",
	"/assets/bb_academy_hrms/bbhr/assets/SalarySlipDetail.DYmQd7Pd.js",
	"/assets/bb_academy_hrms/bbhr/assets/SalarySlips.t9vwBFb5.js",
	"/assets/bb_academy_hrms/bbhr/assets/Segmented.vue_vue_type_script_setup_true_lang.CuT-WocY.js",
	"/assets/bb_academy_hrms/bbhr/assets/SessionChips.vue_vue_type_script_setup_true_lang.gm38yacI.js",
	"/assets/bb_academy_hrms/bbhr/assets/Sheet.vue_vue_type_script_setup_true_lang.DUkIXGx8.js",
	"/assets/bb_academy_hrms/bbhr/assets/ShiftList.DPqjLP1S.css",
	"/assets/bb_academy_hrms/bbhr/assets/ShiftList.vue_vue_type_script_setup_true_lang.BW-tlLcJ.js",
	"/assets/bb_academy_hrms/bbhr/assets/ShiftPlanner.DuM1c-bB.js",
	"/assets/bb_academy_hrms/bbhr/assets/Spot.vue_vue_type_script_setup_true_lang.eaNHllHE.js",
	"/assets/bb_academy_hrms/bbhr/assets/StatTile.vue_vue_type_script_setup_true_lang.CcUXf8nk.js",
	"/assets/bb_academy_hrms/bbhr/assets/StatusBadge.vue_vue_type_script_setup_true_lang.BGgZqEfO.js",
	"/assets/bb_academy_hrms/bbhr/assets/Team.C9paQBZc.js",
	"/assets/bb_academy_hrms/bbhr/assets/TimePicker12.vue_vue_type_script_setup_true_lang.BtNHP1M8.js",
	"/assets/bb_academy_hrms/bbhr/assets/_plugin-vue_export-helper.DlAUqK2U.js",
	"/assets/bb_academy_hrms/bbhr/assets/alert.BX67RVA3.svg",
	"/assets/bb_academy_hrms/bbhr/assets/arrow-left.Dok9B5lq.js",
	"/assets/bb_academy_hrms/bbhr/assets/arrow-right.tVpVP6Ke.js",
	"/assets/bb_academy_hrms/bbhr/assets/attendance.Dwzusxty.svg",
	"/assets/bb_academy_hrms/bbhr/assets/calendar-check.d8zaLgDT.js",
	"/assets/bb_academy_hrms/bbhr/assets/calendar-days.BnMS4Q_c.js",
	"/assets/bb_academy_hrms/bbhr/assets/chart.45I4LjWF.svg",
	"/assets/bb_academy_hrms/bbhr/assets/check.DAdBZS-v.js",
	"/assets/bb_academy_hrms/bbhr/assets/checkin.D1E1Pr0e.svg",
	"/assets/bb_academy_hrms/bbhr/assets/chevron-down.CqGhU3WU.js",
	"/assets/bb_academy_hrms/bbhr/assets/chevron-left.JG39Hl6Q.js",
	"/assets/bb_academy_hrms/bbhr/assets/chevron-right.D85Aj3_I.js",
	"/assets/bb_academy_hrms/bbhr/assets/clock-4.DQ6Gd0hF.js",
	"/assets/bb_academy_hrms/bbhr/assets/clock.L00F83c0.js",
	"/assets/bb_academy_hrms/bbhr/assets/coffee.BtmACMPB.js",
	"/assets/bb_academy_hrms/bbhr/assets/directory.aUNXHluA.svg",
	"/assets/bb_academy_hrms/bbhr/assets/door-open.DwjSwIvm.js",
	"/assets/bb_academy_hrms/bbhr/assets/download._1q3qllR.js",
	"/assets/bb_academy_hrms/bbhr/assets/empty.yir5vKpY.svg",
	"/assets/bb_academy_hrms/bbhr/assets/external-link.BW-8Hyl8.js",
	"/assets/bb_academy_hrms/bbhr/assets/eye.C6bTqedS.js",
	"/assets/bb_academy_hrms/bbhr/assets/fingerprint.DK_gTHGN.js",
	"/assets/bb_academy_hrms/bbhr/assets/format.181Ft44n.js",
	"/assets/bb_academy_hrms/bbhr/assets/holiday.CAZTqgDC.svg",
	"/assets/bb_academy_hrms/bbhr/assets/index.C_fbUbbk.js",
	"/assets/bb_academy_hrms/bbhr/assets/index.Mzz2Hl4v.js",
	"/assets/bb_academy_hrms/bbhr/assets/index.kNv3Lix3.css",
	"/assets/bb_academy_hrms/bbhr/assets/index.oYIK4C13.js",
	"/assets/bb_academy_hrms/bbhr/assets/indian-rupee.TCt0bbp2.js",
	"/assets/bb_academy_hrms/bbhr/assets/leave.CKsyJaG9.svg",
	"/assets/bb_academy_hrms/bbhr/assets/lock.Cr1FUAYY.js",
	"/assets/bb_academy_hrms/bbhr/assets/log-out.DF6yT_gl.js",
	"/assets/bb_academy_hrms/bbhr/assets/login.CAztghva.svg",
	"/assets/bb_academy_hrms/bbhr/assets/mail.BHQxj1ji.js",
	"/assets/bb_academy_hrms/bbhr/assets/map-pin.Db5GuU09.js",
	"/assets/bb_academy_hrms/bbhr/assets/permissions.2BftY5Gw.js",
	"/assets/bb_academy_hrms/bbhr/assets/phone.Bm2nbN6z.js",
	"/assets/bb_academy_hrms/bbhr/assets/plane.otcGONxB.js",
	"/assets/bb_academy_hrms/bbhr/assets/plus.zw6ZXy0M.js",
	"/assets/bb_academy_hrms/bbhr/assets/profile.CTq6XAb9.svg",
	"/assets/bb_academy_hrms/bbhr/assets/refresh-cw.BcIOQc59.js",
	"/assets/bb_academy_hrms/bbhr/assets/salary.BK9gbSfJ.svg",
	"/assets/bb_academy_hrms/bbhr/assets/search.BD1ZDpXz.js",
	"/assets/bb_academy_hrms/bbhr/assets/sessions.BfLq6Pvf.js",
	"/assets/bb_academy_hrms/bbhr/assets/shield-check.CTb6L8Qa.js",
	"/assets/bb_academy_hrms/bbhr/assets/shifts.DBL7uv4Z.js",
	"/assets/bb_academy_hrms/bbhr/assets/smartphone.Dma7_g1j.js",
	"/assets/bb_academy_hrms/bbhr/assets/team.wagy_Pt5.svg",
	"/assets/bb_academy_hrms/bbhr/assets/ui.D-CzI5XI.js",
	"/assets/bb_academy_hrms/bbhr/assets/useNav.Ds5CYOKq.js",
	"/assets/bb_academy_hrms/bbhr/assets/user-check.DqVWGW1t.js",
	"/assets/bb_academy_hrms/bbhr/assets/user-x.BiF2oALg.js",
	"/assets/bb_academy_hrms/bbhr/assets/users-round.COkEmk9H.js",
	"/assets/bb_academy_hrms/bbhr/assets/users.OfTf9gbR.js",
	"/assets/bb_academy_hrms/bbhr/icons/apple-touch-icon.png",
	"/assets/bb_academy_hrms/bbhr/icons/favicon-32.png",
	"/assets/bb_academy_hrms/bbhr/icons/icon-192.png",
	"/assets/bb_academy_hrms/bbhr/icons/icon-512.png",
	"/assets/bb_academy_hrms/bbhr/icons/maskable-512.png",
	"/assets/bb_academy_hrms/bbhr/manifest.json"
]
const CACHE = `bbhr-static-${CACHE_VERSION}`
const ASSET_PATH = "/assets/bb_academy_hrms/bbhr/"
const APP_SCOPE = "/bbhr"

const OFFLINE_HTML = `<!doctype html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#048EFF"><title>Offline · BB HRMS</title>
<style>
body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#FFFFFF;color:#212121;font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.c{max-width:22rem;padding:2rem;text-align:center}.b{width:3.5rem;height:3.5rem;border-radius:1rem;background:#048EFF;color:#fff;display:grid;place-items:center;margin:0 auto 1.25rem;font-weight:900}
h1{font-size:1.25rem;margin:0 0 .5rem}p{color:#808080;margin:0 0 1.5rem}
button{min-height:3rem;padding:0 1.5rem;border:0;border-radius:.75rem;background:#048EFF;color:#fff;font:inherit;font-weight:700;cursor:pointer}
</style></head><body><main class="c"><div class="b">BB</div><h1>You're offline</h1>
<p>BB HRMS needs a connection to check you in and show your attendance and payslips. Nothing is recorded while offline.</p>
<button onclick="location.reload()">Try again</button></main></body></html>`

self.addEventListener("install", (event) => {
	event.waitUntil(
		caches
			.open(CACHE)
			.then((cache) => cache.addAll(PRECACHE))
			.catch(() => undefined),
	)
})

self.addEventListener("activate", (event) => {
	event.waitUntil(
		caches
			.keys()
			.then((keys) => Promise.all(keys.filter((k) => k.startsWith("bbhr-") && k !== CACHE).map((k) => caches.delete(k))))
			.then(() => self.clients.claim()),
	)
})

self.addEventListener("message", (event) => {
	if (event.data && event.data.type === "SKIP_WAITING") self.skipWaiting()
})

self.addEventListener("fetch", (event) => {
	const req = event.request
	if (req.method !== "GET") return
	const url = new URL(req.url)
	if (url.origin !== self.location.origin) return

	// pages: network only, offline notice as fallback - never cached
	if (req.mode === "navigate" && (url.pathname === APP_SCOPE || url.pathname.startsWith(APP_SCOPE + "/"))) {
		event.respondWith(
			fetch(req).catch(
				() => new Response(OFFLINE_HTML, { status: 503, headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" } }),
			),
		)
		return
	}

	// only our own static build output is ever cached
	if (!url.pathname.startsWith(ASSET_PATH) || url.search) return

	event.respondWith(
		caches.open(CACHE).then(async (cache) => {
			const hit = await cache.match(req)
			const hashed = url.pathname.startsWith(ASSET_PATH + "assets/")
			if (hit && hashed) return hit
			const network = fetch(req)
				.then((res) => {
					if (res.ok && res.type === "basic") cache.put(req, res.clone())
					return res
				})
				.catch(() => hit || Response.error())
			return hit || network
		}),
	)
})
