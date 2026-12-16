"""Portal sidebar (/me and other portal pages): list the apps, not ERPNext.

The stock portal sidebar lists ERPNext portal pages (Quotations, Orders,
Invoices, ...), which mean nothing here. Instead show one link per app
installed on this site that the user can open, pointing at that app's Desk
workspace.
"""

from urllib.parse import quote

import frappe
from frappe.desk.desktop import get_workspace_sidebar_items

CACHE_KEY = "bb_portal_app_links"
CACHE_TTL = 300  # seconds


def update_website_context(context):
	"""update_website_context hook: replace the portal menu with app links."""
	if frappe.session.user == "Guest" or not context.get("show_sidebar"):
		return
	if context.get("website_sidebar"):  # a page with its own sidebar keeps it
		return
	context.sidebar_items = app_links()


def app_links():
	key = f"{CACHE_KEY}:{frappe.session.user}"
	links = frappe.cache.get_value(key)
	if links is None:
		links = _build_app_links()
		frappe.cache.set_value(key, links, expires_in_sec=CACHE_TTL)
	return links


def _build_app_links():
	if not frappe.db.get_value("User", frappe.session.user, "user_type") == "System User":
		return []

	module_app = dict(frappe.get_all("Module Def", fields=["name", "app_name"], as_list=True))

	# Workspaces the user may open, already in sidebar order (sequence_id).
	by_app = {}
	for page in get_workspace_sidebar_items().get("pages", []):
		if page.get("is_hidden") or page.get("parent_page") or not page.get("public"):
			continue
		app = module_app.get(page.get("module"))
		if app and app != "frappe":
			by_app.setdefault(app, []).append(page)

	links = []
	for app in frappe.get_installed_apps():
		pages = by_app.get(app)
		if not pages:
			continue
		first = pages[0]
		# An app with one workspace is known by that workspace's name (BB HR,
		# Inventory, ...); one with several by the app's own title.
		title = (first.get("label") or first.get("title") or first.get("name")) if len(pages) == 1 else _app_title(app)
		links.append({"title": title, "route": "/app/" + _slug(first.get("name"))})
	return links


def _app_title(app):
	screen = frappe.get_hooks("add_to_apps_screen", app_name=app)
	if screen and screen[0].get("title"):
		return screen[0]["title"]
	return (frappe.get_hooks("app_title", app_name=app) or [app])[0]


def _slug(name):
	# Same as frappe.router.slug in the Desk: lower case, spaces to hyphens.
	return quote(name.lower().replace(" ", "-"))
