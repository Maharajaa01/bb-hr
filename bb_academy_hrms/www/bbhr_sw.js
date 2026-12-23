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

const CACHE_VERSION = "1797765407572"
const PRECACHE = [
	"/assets/bb_academy_hrms/bbhr/assets/AppBar.vue_vue_type_script_setup_true_lang.CRRBNcT7.js",
	"/assets/bb_academy_hrms/bbhr/assets/AppButton.vue_vue_type_script_setup_true_lang.x-Lu2rz4.js",
	"/assets/bb_academy_hrms/bbhr/assets/AppShell.BMJg975y.js",
	"/assets/bb_academy_hrms/bbhr/assets/Approvals.ChhqVn8p.js",
	"/assets/bb_academy_hrms/bbhr/assets/AttendanceCalendar.B3KXW2lI.css",
	"/assets/bb_academy_hrms/bbhr/assets/AttendanceCalendar.qhHWKXpe.js",
	"/assets/bb_academy_hrms/bbhr/assets/AttendanceHistory.Clw5KcFK.js",
	"/assets/bb_academy_hrms/bbhr/assets/Avatar.vue_vue_type_script_setup_true_lang.D62qgQwp.js",
	"/assets/bb_academy_hrms/bbhr/assets/BiometricPending.CToIycnD.js",
	"/assets/bb_academy_hrms/bbhr/assets/BiometricPendingCard.vue_vue_type_script_setup_true_lang.M_HC9WEg.js",
	"/assets/bb_academy_hrms/bbhr/assets/BrandLogo.DyFweGg1.js",
	"/assets/bb_academy_hrms/bbhr/assets/CheckIn.CyUR40Ga.js",
	"/assets/bb_academy_hrms/bbhr/assets/CheckinReport.D3morZ5m.js",
	"/assets/bb_academy_hrms/bbhr/assets/Dashboard.nrZnK5o1.js",
	"/assets/bb_academy_hrms/bbhr/assets/Directory.DZu09W7q.js",
	"/assets/bb_academy_hrms/bbhr/assets/EmptyState.vue_vue_type_script_setup_true_lang.rD-P0hgo.js",
	"/assets/bb_academy_hrms/bbhr/assets/ErrorState.vue_vue_type_script_setup_true_lang.B4wKepz3.js",
	"/assets/bb_academy_hrms/bbhr/assets/Forbidden.pJqb52K4.js",
	"/assets/bb_academy_hrms/bbhr/assets/Hierarchy.BMUfmnQJ.css",
	"/assets/bb_academy_hrms/bbhr/assets/Hierarchy.D1KwpFHM.js",
	"/assets/bb_academy_hrms/bbhr/assets/Holidays.DEgihPBO.js",
	"/assets/bb_academy_hrms/bbhr/assets/HrDashboard.BVNrgxW6.js",
	"/assets/bb_academy_hrms/bbhr/assets/IconButton.vue_vue_type_script_setup_true_lang.D8QA38RP.js",
	"/assets/bb_academy_hrms/bbhr/assets/IncompleteProfiles.Ca068d-M.js",
	"/assets/bb_academy_hrms/bbhr/assets/IncompleteProfilesCard.vue_vue_type_script_setup_true_lang.DuTAszm5.js",
	"/assets/bb_academy_hrms/bbhr/assets/LogTable.vue_vue_type_script_setup_true_lang.CrQ2IZRC.js",
	"/assets/bb_academy_hrms/bbhr/assets/Login.DJ5W89eU.js",
	"/assets/bb_academy_hrms/bbhr/assets/NoEmployee.CpmUMEMW.js",
	"/assets/bb_academy_hrms/bbhr/assets/NotFound.CN1sb110.js",
	"/assets/bb_academy_hrms/bbhr/assets/Pagination.vue_vue_type_script_setup_true_lang.CefuzNnK.js",
	"/assets/bb_academy_hrms/bbhr/assets/Permissions.CtMdPVYM.js",
	"/assets/bb_academy_hrms/bbhr/assets/Profile.DrZjvWD8.js",
	"/assets/bb_academy_hrms/bbhr/assets/QuickLinkTile.vue_vue_type_script_setup_true_lang.CU-vt0l9.js",
	"/assets/bb_academy_hrms/bbhr/assets/RequestCard.vue_vue_type_script_setup_true_lang.DEz0luez.js",
	"/assets/bb_academy_hrms/bbhr/assets/SalaryRules.BvC9EvAb.js",
	"/assets/bb_academy_hrms/bbhr/assets/SalarySlipDetail.DAaLn7t_.js",
	"/assets/bb_academy_hrms/bbhr/assets/SalarySlips.Bnt34tLg.js",
	"/assets/bb_academy_hrms/bbhr/assets/Segmented.vue_vue_type_script_setup_true_lang.BJKVNB0U.js",
	"/assets/bb_academy_hrms/bbhr/assets/SessionChips.vue_vue_type_script_setup_true_lang.C50PX19L.js",
	"/assets/bb_academy_hrms/bbhr/assets/Sheet.vue_vue_type_script_setup_true_lang.CY9iunEg.js",
	"/assets/bb_academy_hrms/bbhr/assets/ShiftPlanner.CqpSl25G.js",
	"/assets/bb_academy_hrms/bbhr/assets/Spot.vue_vue_type_script_setup_true_lang.sk8S_2OL.js",
	"/assets/bb_academy_hrms/bbhr/assets/StaffProfile.Dqx39xo8.js",
	"/assets/bb_academy_hrms/bbhr/assets/StatTile.vue_vue_type_script_setup_true_lang.DD3qlzKc.js",
	"/assets/bb_academy_hrms/bbhr/assets/StatusBadge.vue_vue_type_script_setup_true_lang.CG_EMsNr.js",
	"/assets/bb_academy_hrms/bbhr/assets/Team.Bd5qjnxf.js",
	"/assets/bb_academy_hrms/bbhr/assets/TimePicker12.vue_vue_type_script_setup_true_lang.BN0GvDyO.js",
	"/assets/bb_academy_hrms/bbhr/assets/WorkDays.DPqjLP1S.css",
	"/assets/bb_academy_hrms/bbhr/assets/WorkDays.vue_vue_type_script_setup_true_lang.B7m2jLDQ.js",
	"/assets/bb_academy_hrms/bbhr/assets/_plugin-vue_export-helper.DlAUqK2U.js",
	"/assets/bb_academy_hrms/bbhr/assets/alert.BX67RVA3.svg",
	"/assets/bb_academy_hrms/bbhr/assets/arrow-left.BPu36ffA.js",
	"/assets/bb_academy_hrms/bbhr/assets/arrow-right.DYKwnyE0.js",
	"/assets/bb_academy_hrms/bbhr/assets/attendance.Dwzusxty.svg",
	"/assets/bb_academy_hrms/bbhr/assets/calendar-clock._OJK7v72.js",
	"/assets/bb_academy_hrms/bbhr/assets/calendar-days.CMz5uNu-.js",
	"/assets/bb_academy_hrms/bbhr/assets/calendar-off._8FMhNr7.js",
	"/assets/bb_academy_hrms/bbhr/assets/calendar-x.z77n5Zo-.js",
	"/assets/bb_academy_hrms/bbhr/assets/chart.45I4LjWF.svg",
	"/assets/bb_academy_hrms/bbhr/assets/check.CK5BsuSd.js",
	"/assets/bb_academy_hrms/bbhr/assets/checkin.D1E1Pr0e.svg",
	"/assets/bb_academy_hrms/bbhr/assets/chevron-left.Dizv336N.js",
	"/assets/bb_academy_hrms/bbhr/assets/chevron-right.Dv1W0mjv.js",
	"/assets/bb_academy_hrms/bbhr/assets/clipboard-check.TxrNQrDI.js",
	"/assets/bb_academy_hrms/bbhr/assets/clock-4.C1UgGsvr.js",
	"/assets/bb_academy_hrms/bbhr/assets/clock.pq_58Uwm.js",
	"/assets/bb_academy_hrms/bbhr/assets/directory.aUNXHluA.svg",
	"/assets/bb_academy_hrms/bbhr/assets/door-open.CwpL2iyA.js",
	"/assets/bb_academy_hrms/bbhr/assets/download.8BL2i9to.js",
	"/assets/bb_academy_hrms/bbhr/assets/empty.yir5vKpY.svg",
	"/assets/bb_academy_hrms/bbhr/assets/external-link.DwVlGtUz.js",
	"/assets/bb_academy_hrms/bbhr/assets/eye.ZCXdRnuW.js",
	"/assets/bb_academy_hrms/bbhr/assets/fingerprint.Cnp_5RkA.js",
	"/assets/bb_academy_hrms/bbhr/assets/format.CsEx7Fzl.js",
	"/assets/bb_academy_hrms/bbhr/assets/holiday.CAZTqgDC.svg",
	"/assets/bb_academy_hrms/bbhr/assets/holidays.CgnrpY95.js",
	"/assets/bb_academy_hrms/bbhr/assets/index.BIplnHrt.js",
	"/assets/bb_academy_hrms/bbhr/assets/index.BhLPZR6Z.js",
	"/assets/bb_academy_hrms/bbhr/assets/index.BrAOHifj.css",
	"/assets/bb_academy_hrms/bbhr/assets/index.oVsT8WCa.js",
	"/assets/bb_academy_hrms/bbhr/assets/indian-rupee.CK_jLj0f.js",
	"/assets/bb_academy_hrms/bbhr/assets/leave.CKsyJaG9.svg",
	"/assets/bb_academy_hrms/bbhr/assets/lock.uuixZ6j3.js",
	"/assets/bb_academy_hrms/bbhr/assets/log-out.DkDq4vtd.js",
	"/assets/bb_academy_hrms/bbhr/assets/login.CAztghva.svg",
	"/assets/bb_academy_hrms/bbhr/assets/mail.3Icv5V5D.js",
	"/assets/bb_academy_hrms/bbhr/assets/map-pin.DGm3aLKk.js",
	"/assets/bb_academy_hrms/bbhr/assets/permissions.BIEI2f8w.js",
	"/assets/bb_academy_hrms/bbhr/assets/phone.B6HVxIMo.js",
	"/assets/bb_academy_hrms/bbhr/assets/plane.B7WX9Ff4.js",
	"/assets/bb_academy_hrms/bbhr/assets/plus.Dm_t5lD4.js",
	"/assets/bb_academy_hrms/bbhr/assets/profile.CTq6XAb9.svg",
	"/assets/bb_academy_hrms/bbhr/assets/refresh-cw.C1IQeumS.js",
	"/assets/bb_academy_hrms/bbhr/assets/salary.BK9gbSfJ.svg",
	"/assets/bb_academy_hrms/bbhr/assets/search.BbP1jePH.js",
	"/assets/bb_academy_hrms/bbhr/assets/sessions.C7KInw-d.js",
	"/assets/bb_academy_hrms/bbhr/assets/shield-check.2bQlBCsk.js",
	"/assets/bb_academy_hrms/bbhr/assets/shifts.DyNafdEP.js",
	"/assets/bb_academy_hrms/bbhr/assets/smartphone.DgbERhMV.js",
	"/assets/bb_academy_hrms/bbhr/assets/team.wagy_Pt5.svg",
	"/assets/bb_academy_hrms/bbhr/assets/ui.D8oxS7HH.js",
	"/assets/bb_academy_hrms/bbhr/assets/useNav.DoV2Kl24.js",
	"/assets/bb_academy_hrms/bbhr/assets/useResource.DJppLinq.js",
	"/assets/bb_academy_hrms/bbhr/assets/useScrollLock.B_hmQLBp.js",
	"/assets/bb_academy_hrms/bbhr/assets/user-check.DbrZjfQB.js",
	"/assets/bb_academy_hrms/bbhr/assets/user-x.BL0_ohpa.js",
	"/assets/bb_academy_hrms/bbhr/assets/users-round.Beae3mK_.js",
	"/assets/bb_academy_hrms/bbhr/assets/users.BSSsGjvW.js",
	"/assets/bb_academy_hrms/bbhr/assets/wifi-off.CrnivSMJ.js",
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
