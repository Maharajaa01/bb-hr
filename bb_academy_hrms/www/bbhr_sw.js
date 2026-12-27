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

const CACHE_VERSION = "1798225336081"
const PRECACHE = [
	"/assets/bb_academy_hrms/bbhr/assets/AppBar.vue_vue_type_script_setup_true_lang.D07PPyQV.js",
	"/assets/bb_academy_hrms/bbhr/assets/AppButton.vue_vue_type_script_setup_true_lang.BBZOvrIX.js",
	"/assets/bb_academy_hrms/bbhr/assets/AppShell.C8S6C91n.js",
	"/assets/bb_academy_hrms/bbhr/assets/Approvals.CijtHsoH.js",
	"/assets/bb_academy_hrms/bbhr/assets/AttendanceCalendar.B3KXW2lI.css",
	"/assets/bb_academy_hrms/bbhr/assets/AttendanceCalendar.BJ-jETaq.js",
	"/assets/bb_academy_hrms/bbhr/assets/AttendanceHistory.BStl6GXP.js",
	"/assets/bb_academy_hrms/bbhr/assets/Avatar.vue_vue_type_script_setup_true_lang.BsnxOZjd.js",
	"/assets/bb_academy_hrms/bbhr/assets/BiometricPending.DOJeTOjO.js",
	"/assets/bb_academy_hrms/bbhr/assets/BiometricPendingCard.vue_vue_type_script_setup_true_lang.BeMfEJw_.js",
	"/assets/bb_academy_hrms/bbhr/assets/BrandLogo.CnWcQsjX.js",
	"/assets/bb_academy_hrms/bbhr/assets/CheckIn.BE50P07_.js",
	"/assets/bb_academy_hrms/bbhr/assets/CheckinReport.d4-pFRk2.js",
	"/assets/bb_academy_hrms/bbhr/assets/Dashboard.COOTyBkl.js",
	"/assets/bb_academy_hrms/bbhr/assets/Directory.BPEDjpHa.js",
	"/assets/bb_academy_hrms/bbhr/assets/EmptyState.vue_vue_type_script_setup_true_lang.CIjsCZ6f.js",
	"/assets/bb_academy_hrms/bbhr/assets/Forbidden.mczCfz7V.js",
	"/assets/bb_academy_hrms/bbhr/assets/Hierarchy.BMUfmnQJ.css",
	"/assets/bb_academy_hrms/bbhr/assets/Hierarchy.DVGQFbBN.js",
	"/assets/bb_academy_hrms/bbhr/assets/Holidays.B7ntMRw2.js",
	"/assets/bb_academy_hrms/bbhr/assets/HrDashboard.gMTrMLhp.js",
	"/assets/bb_academy_hrms/bbhr/assets/IconButton.vue_vue_type_script_setup_true_lang.DPtwC_ox.js",
	"/assets/bb_academy_hrms/bbhr/assets/IncompleteProfiles.CAHEZGKk.js",
	"/assets/bb_academy_hrms/bbhr/assets/IncompleteProfilesCard.vue_vue_type_script_setup_true_lang.CmBDHzDK.js",
	"/assets/bb_academy_hrms/bbhr/assets/LogTable.vue_vue_type_script_setup_true_lang.DN1YfS6E.js",
	"/assets/bb_academy_hrms/bbhr/assets/Login.JzeNRK4A.js",
	"/assets/bb_academy_hrms/bbhr/assets/NoEmployee.Zx4bj6Ev.js",
	"/assets/bb_academy_hrms/bbhr/assets/NotFound.Bl5PD67Z.js",
	"/assets/bb_academy_hrms/bbhr/assets/Pagination.vue_vue_type_script_setup_true_lang.-fex9kkc.js",
	"/assets/bb_academy_hrms/bbhr/assets/Permissions.D52fTVcO.js",
	"/assets/bb_academy_hrms/bbhr/assets/Profile.BPSnMfdK.js",
	"/assets/bb_academy_hrms/bbhr/assets/QuickLinkTile.vue_vue_type_script_setup_true_lang.BYBCMc4t.js",
	"/assets/bb_academy_hrms/bbhr/assets/RequestCard.vue_vue_type_script_setup_true_lang.DPQlJiSH.js",
	"/assets/bb_academy_hrms/bbhr/assets/SalaryRules.B6c46itV.js",
	"/assets/bb_academy_hrms/bbhr/assets/SalarySlipDetail.BV1Zn8Ja.js",
	"/assets/bb_academy_hrms/bbhr/assets/SalarySlips.BctDfOz4.js",
	"/assets/bb_academy_hrms/bbhr/assets/Segmented.vue_vue_type_script_setup_true_lang.CX9XwWWN.js",
	"/assets/bb_academy_hrms/bbhr/assets/SessionChips.vue_vue_type_script_setup_true_lang.Dit0FJqG.js",
	"/assets/bb_academy_hrms/bbhr/assets/Sheet.vue_vue_type_script_setup_true_lang.V6vlLLr0.js",
	"/assets/bb_academy_hrms/bbhr/assets/ShiftPlanner.BKoQaMto.js",
	"/assets/bb_academy_hrms/bbhr/assets/Spot.vue_vue_type_script_setup_true_lang.DkU5v6ST.js",
	"/assets/bb_academy_hrms/bbhr/assets/StaffProfile.BPU1V6z6.js",
	"/assets/bb_academy_hrms/bbhr/assets/StatTile.vue_vue_type_script_setup_true_lang.D62PJnyw.js",
	"/assets/bb_academy_hrms/bbhr/assets/StatusBadge.vue_vue_type_script_setup_true_lang.CV5_AsR6.js",
	"/assets/bb_academy_hrms/bbhr/assets/Team.Cv47zYnu.js",
	"/assets/bb_academy_hrms/bbhr/assets/TimePicker12.vue_vue_type_script_setup_true_lang.Cnij2gkv.js",
	"/assets/bb_academy_hrms/bbhr/assets/WorkDays.DPqjLP1S.css",
	"/assets/bb_academy_hrms/bbhr/assets/WorkDays.vue_vue_type_script_setup_true_lang.ByLZjzJi.js",
	"/assets/bb_academy_hrms/bbhr/assets/_plugin-vue_export-helper.DlAUqK2U.js",
	"/assets/bb_academy_hrms/bbhr/assets/alert.BX67RVA3.svg",
	"/assets/bb_academy_hrms/bbhr/assets/arrow-left.CJCqNo3j.js",
	"/assets/bb_academy_hrms/bbhr/assets/arrow-right.E6nUEmN2.js",
	"/assets/bb_academy_hrms/bbhr/assets/attendance.Dwzusxty.svg",
	"/assets/bb_academy_hrms/bbhr/assets/calendar-clock.BfqnBypZ.js",
	"/assets/bb_academy_hrms/bbhr/assets/calendar-days.DdDfW2MM.js",
	"/assets/bb_academy_hrms/bbhr/assets/calendar-off.CdzJvK5M.js",
	"/assets/bb_academy_hrms/bbhr/assets/calendar-x.BUzMtvUs.js",
	"/assets/bb_academy_hrms/bbhr/assets/chart.45I4LjWF.svg",
	"/assets/bb_academy_hrms/bbhr/assets/check.CkyBVk4S.js",
	"/assets/bb_academy_hrms/bbhr/assets/checkin.D1E1Pr0e.svg",
	"/assets/bb_academy_hrms/bbhr/assets/chevron-left.DqmpNFWF.js",
	"/assets/bb_academy_hrms/bbhr/assets/chevron-right.CumSzYRz.js",
	"/assets/bb_academy_hrms/bbhr/assets/clipboard-check.B_UUtWjD.js",
	"/assets/bb_academy_hrms/bbhr/assets/clock-4.B-tRmlvn.js",
	"/assets/bb_academy_hrms/bbhr/assets/clock.BdsdkmCF.js",
	"/assets/bb_academy_hrms/bbhr/assets/directory.aUNXHluA.svg",
	"/assets/bb_academy_hrms/bbhr/assets/door-open.DBRVzrCW.js",
	"/assets/bb_academy_hrms/bbhr/assets/download.NZmUydMR.js",
	"/assets/bb_academy_hrms/bbhr/assets/empty.yir5vKpY.svg",
	"/assets/bb_academy_hrms/bbhr/assets/external-link.AT2flLBE.js",
	"/assets/bb_academy_hrms/bbhr/assets/eye.9cwDDTNL.js",
	"/assets/bb_academy_hrms/bbhr/assets/fingerprint.BF4acvva.js",
	"/assets/bb_academy_hrms/bbhr/assets/format.3gATMNt6.js",
	"/assets/bb_academy_hrms/bbhr/assets/holiday.CAZTqgDC.svg",
	"/assets/bb_academy_hrms/bbhr/assets/holidays.CgnrpY95.js",
	"/assets/bb_academy_hrms/bbhr/assets/index.2PbwWgiB.js",
	"/assets/bb_academy_hrms/bbhr/assets/index.BUL9Kr3p.js",
	"/assets/bb_academy_hrms/bbhr/assets/index.BrAOHifj.css",
	"/assets/bb_academy_hrms/bbhr/assets/index.CS7RjpUd.js",
	"/assets/bb_academy_hrms/bbhr/assets/indian-rupee.DNqXsrt_.js",
	"/assets/bb_academy_hrms/bbhr/assets/leave.CKsyJaG9.svg",
	"/assets/bb_academy_hrms/bbhr/assets/lock.DTAZZM2S.js",
	"/assets/bb_academy_hrms/bbhr/assets/log-out.B5XVfDuD.js",
	"/assets/bb_academy_hrms/bbhr/assets/login.CAztghva.svg",
	"/assets/bb_academy_hrms/bbhr/assets/mail.BJTXw5n-.js",
	"/assets/bb_academy_hrms/bbhr/assets/map-pin.pPekXMqM.js",
	"/assets/bb_academy_hrms/bbhr/assets/permissions.BlZC6aaE.js",
	"/assets/bb_academy_hrms/bbhr/assets/phone.CSU5lpqR.js",
	"/assets/bb_academy_hrms/bbhr/assets/plane.BXIrVmzA.js",
	"/assets/bb_academy_hrms/bbhr/assets/plus.B_rAsCq3.js",
	"/assets/bb_academy_hrms/bbhr/assets/profile.CTq6XAb9.svg",
	"/assets/bb_academy_hrms/bbhr/assets/refresh-cw.BlEaceme.js",
	"/assets/bb_academy_hrms/bbhr/assets/salary.BK9gbSfJ.svg",
	"/assets/bb_academy_hrms/bbhr/assets/search.D9GT9ymL.js",
	"/assets/bb_academy_hrms/bbhr/assets/sessions.C7KInw-d.js",
	"/assets/bb_academy_hrms/bbhr/assets/shield-check.B1lIrYbi.js",
	"/assets/bb_academy_hrms/bbhr/assets/shifts.DxMFLQGg.js",
	"/assets/bb_academy_hrms/bbhr/assets/smartphone.-_aJCp5l.js",
	"/assets/bb_academy_hrms/bbhr/assets/team.wagy_Pt5.svg",
	"/assets/bb_academy_hrms/bbhr/assets/ui.CWaaU19L.js",
	"/assets/bb_academy_hrms/bbhr/assets/useNav.rhj9oPBK.js",
	"/assets/bb_academy_hrms/bbhr/assets/useResource.xxEnd-ao.js",
	"/assets/bb_academy_hrms/bbhr/assets/useScrollLock.BtdZZ9DK.js",
	"/assets/bb_academy_hrms/bbhr/assets/user-check.II8WLDu7.js",
	"/assets/bb_academy_hrms/bbhr/assets/user-x.BtZBPVd7.js",
	"/assets/bb_academy_hrms/bbhr/assets/users-round.DwPrHOEx.js",
	"/assets/bb_academy_hrms/bbhr/assets/users.15TZCJIW.js",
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
