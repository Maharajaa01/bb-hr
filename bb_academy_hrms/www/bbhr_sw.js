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

const CACHE_VERSION = "1797502001468"
const PRECACHE = [
	"/assets/bb_academy_hrms/bbhr/assets/AppBar.vue_vue_type_script_setup_true_lang.aVFEWAXy.js",
	"/assets/bb_academy_hrms/bbhr/assets/AppButton.vue_vue_type_script_setup_true_lang.m2TMJvoz.js",
	"/assets/bb_academy_hrms/bbhr/assets/AppShell.DuH208e2.js",
	"/assets/bb_academy_hrms/bbhr/assets/Approvals.fpz-1qef.js",
	"/assets/bb_academy_hrms/bbhr/assets/AttendanceCalendar.vue_vue_type_script_setup_true_lang.DIvT43OQ.js",
	"/assets/bb_academy_hrms/bbhr/assets/AttendanceHistory.1s8DqPob.js",
	"/assets/bb_academy_hrms/bbhr/assets/Avatar.vue_vue_type_script_setup_true_lang.5OXlesnl.js",
	"/assets/bb_academy_hrms/bbhr/assets/BrandLogo.Bw-F9jQP.js",
	"/assets/bb_academy_hrms/bbhr/assets/CheckIn.DraMEnQB.js",
	"/assets/bb_academy_hrms/bbhr/assets/CheckinReport.CAU0WjHQ.js",
	"/assets/bb_academy_hrms/bbhr/assets/Dashboard.DNaJB4Pf.js",
	"/assets/bb_academy_hrms/bbhr/assets/Directory.Dm8ThGpy.js",
	"/assets/bb_academy_hrms/bbhr/assets/EmptyState.vue_vue_type_script_setup_true_lang.BWawSbn9.js",
	"/assets/bb_academy_hrms/bbhr/assets/ErrorState.vue_vue_type_script_setup_true_lang.mlEt179P.js",
	"/assets/bb_academy_hrms/bbhr/assets/Forbidden.CabC8ZjT.js",
	"/assets/bb_academy_hrms/bbhr/assets/Hierarchy.BxTY71lx.js",
	"/assets/bb_academy_hrms/bbhr/assets/Hierarchy.CGsFJr5e.css",
	"/assets/bb_academy_hrms/bbhr/assets/Holidays.B0T3-o2K.js",
	"/assets/bb_academy_hrms/bbhr/assets/HrDashboard.CucfKyRN.js",
	"/assets/bb_academy_hrms/bbhr/assets/IconButton.vue_vue_type_script_setup_true_lang.B7KgrEI7.js",
	"/assets/bb_academy_hrms/bbhr/assets/LogTable.vue_vue_type_script_setup_true_lang.5sN4f76A.js",
	"/assets/bb_academy_hrms/bbhr/assets/Login.BPV39Vb5.js",
	"/assets/bb_academy_hrms/bbhr/assets/NoEmployee.BVZptxpx.js",
	"/assets/bb_academy_hrms/bbhr/assets/NotFound.BmKpEd6h.js",
	"/assets/bb_academy_hrms/bbhr/assets/Pagination.vue_vue_type_script_setup_true_lang.Du7BYCsd.js",
	"/assets/bb_academy_hrms/bbhr/assets/Permissions.BxFnEGiP.js",
	"/assets/bb_academy_hrms/bbhr/assets/Profile.DT3gpp53.js",
	"/assets/bb_academy_hrms/bbhr/assets/QuickLinkTile.vue_vue_type_script_setup_true_lang.C1S7gp96.js",
	"/assets/bb_academy_hrms/bbhr/assets/RequestCard.vue_vue_type_script_setup_true_lang.Ce3bioEo.js",
	"/assets/bb_academy_hrms/bbhr/assets/SalaryRules.rU6SBpzX.js",
	"/assets/bb_academy_hrms/bbhr/assets/SalarySlipDetail.BQcimqZ3.js",
	"/assets/bb_academy_hrms/bbhr/assets/SalarySlips.aAk4hsSW.js",
	"/assets/bb_academy_hrms/bbhr/assets/Segmented.vue_vue_type_script_setup_true_lang.D5mub0CH.js",
	"/assets/bb_academy_hrms/bbhr/assets/SessionChips.vue_vue_type_script_setup_true_lang.BOnR81r3.js",
	"/assets/bb_academy_hrms/bbhr/assets/Sheet.vue_vue_type_script_setup_true_lang.DBldmdiK.js",
	"/assets/bb_academy_hrms/bbhr/assets/ShiftPlanner.sABcyD5m.js",
	"/assets/bb_academy_hrms/bbhr/assets/Spot.vue_vue_type_script_setup_true_lang.DtVPA2og.js",
	"/assets/bb_academy_hrms/bbhr/assets/StaffProfile.Bydvb8mB.js",
	"/assets/bb_academy_hrms/bbhr/assets/StatTile.vue_vue_type_script_setup_true_lang.Ceat4MWm.js",
	"/assets/bb_academy_hrms/bbhr/assets/StatusBadge.vue_vue_type_script_setup_true_lang.DRoSfQZV.js",
	"/assets/bb_academy_hrms/bbhr/assets/Team.w8zP0_1C.js",
	"/assets/bb_academy_hrms/bbhr/assets/TimePicker12.vue_vue_type_script_setup_true_lang.Pv0KhypW.js",
	"/assets/bb_academy_hrms/bbhr/assets/WorkDays.DPqjLP1S.css",
	"/assets/bb_academy_hrms/bbhr/assets/WorkDays.vue_vue_type_script_setup_true_lang.BY7qp6fW.js",
	"/assets/bb_academy_hrms/bbhr/assets/_plugin-vue_export-helper.DlAUqK2U.js",
	"/assets/bb_academy_hrms/bbhr/assets/alert.BX67RVA3.svg",
	"/assets/bb_academy_hrms/bbhr/assets/arrow-left.CV34wE67.js",
	"/assets/bb_academy_hrms/bbhr/assets/arrow-right.C3XpzDfV.js",
	"/assets/bb_academy_hrms/bbhr/assets/attendance.Dwzusxty.svg",
	"/assets/bb_academy_hrms/bbhr/assets/calendar-check.BC0P8mT1.js",
	"/assets/bb_academy_hrms/bbhr/assets/calendar-days.BQMDGgc2.js",
	"/assets/bb_academy_hrms/bbhr/assets/calendar-off.Duap2-ez.js",
	"/assets/bb_academy_hrms/bbhr/assets/chart.45I4LjWF.svg",
	"/assets/bb_academy_hrms/bbhr/assets/check.B7b6CYY-.js",
	"/assets/bb_academy_hrms/bbhr/assets/checkin.D1E1Pr0e.svg",
	"/assets/bb_academy_hrms/bbhr/assets/chevron-down.Yg8F3FKs.js",
	"/assets/bb_academy_hrms/bbhr/assets/chevron-left.BYrWjRIF.js",
	"/assets/bb_academy_hrms/bbhr/assets/chevron-right.Dn67dz75.js",
	"/assets/bb_academy_hrms/bbhr/assets/clock-4.I3lVfCcI.js",
	"/assets/bb_academy_hrms/bbhr/assets/clock.BycTOUsX.js",
	"/assets/bb_academy_hrms/bbhr/assets/coffee.de_amQa5.js",
	"/assets/bb_academy_hrms/bbhr/assets/directory.aUNXHluA.svg",
	"/assets/bb_academy_hrms/bbhr/assets/door-open.DQOIgBLl.js",
	"/assets/bb_academy_hrms/bbhr/assets/download.AxAut4-E.js",
	"/assets/bb_academy_hrms/bbhr/assets/empty.yir5vKpY.svg",
	"/assets/bb_academy_hrms/bbhr/assets/eye.BLl_tvEN.js",
	"/assets/bb_academy_hrms/bbhr/assets/fingerprint.BuZzrk6H.js",
	"/assets/bb_academy_hrms/bbhr/assets/format.AHmdx2u7.js",
	"/assets/bb_academy_hrms/bbhr/assets/holiday.CAZTqgDC.svg",
	"/assets/bb_academy_hrms/bbhr/assets/index.BYzVkmKD.js",
	"/assets/bb_academy_hrms/bbhr/assets/index.CeRc7wwp.js",
	"/assets/bb_academy_hrms/bbhr/assets/index.Cydg7gMH.js",
	"/assets/bb_academy_hrms/bbhr/assets/index.Sce3VlQb.css",
	"/assets/bb_academy_hrms/bbhr/assets/indian-rupee.BON1TQY9.js",
	"/assets/bb_academy_hrms/bbhr/assets/leave.CKsyJaG9.svg",
	"/assets/bb_academy_hrms/bbhr/assets/lock.Cp-NPaR9.js",
	"/assets/bb_academy_hrms/bbhr/assets/log-out.BtivqS8O.js",
	"/assets/bb_academy_hrms/bbhr/assets/login.CAztghva.svg",
	"/assets/bb_academy_hrms/bbhr/assets/mail.DqWB_RFC.js",
	"/assets/bb_academy_hrms/bbhr/assets/map-pin.D9FVjwfN.js",
	"/assets/bb_academy_hrms/bbhr/assets/permissions.M_revzmr.js",
	"/assets/bb_academy_hrms/bbhr/assets/phone.yKAMBwlL.js",
	"/assets/bb_academy_hrms/bbhr/assets/plane.D2Cax3ft.js",
	"/assets/bb_academy_hrms/bbhr/assets/plus.BpUfkImw.js",
	"/assets/bb_academy_hrms/bbhr/assets/profile.CTq6XAb9.svg",
	"/assets/bb_academy_hrms/bbhr/assets/refresh-cw.CXxN0qDR.js",
	"/assets/bb_academy_hrms/bbhr/assets/salary.BK9gbSfJ.svg",
	"/assets/bb_academy_hrms/bbhr/assets/search.DI5XJ--B.js",
	"/assets/bb_academy_hrms/bbhr/assets/sessions.C7KInw-d.js",
	"/assets/bb_academy_hrms/bbhr/assets/shield-check.D3fnwnda.js",
	"/assets/bb_academy_hrms/bbhr/assets/shifts.C7HBN1ZG.js",
	"/assets/bb_academy_hrms/bbhr/assets/smartphone.wr03qFkF.js",
	"/assets/bb_academy_hrms/bbhr/assets/team.wagy_Pt5.svg",
	"/assets/bb_academy_hrms/bbhr/assets/ui.DlibiDfM.js",
	"/assets/bb_academy_hrms/bbhr/assets/useNav.BtstysY4.js",
	"/assets/bb_academy_hrms/bbhr/assets/useScrollLock.DXudynpi.js",
	"/assets/bb_academy_hrms/bbhr/assets/user-check.D-RxM0IH.js",
	"/assets/bb_academy_hrms/bbhr/assets/user-x.4IL3Aopp.js",
	"/assets/bb_academy_hrms/bbhr/assets/users-round.C0UGE17O.js",
	"/assets/bb_academy_hrms/bbhr/assets/users.CedQRx-4.js",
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
