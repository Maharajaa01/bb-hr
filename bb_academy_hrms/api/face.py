"""Face-verified check-in.

The first punch with face verification on enrols the employee's face; every later punch
must match it. All matching runs here; the client only captures frames.

A scan is a few frames looking straight at the camera ("front") plus a few frames taken
while the employee turns their head in each direction the server asked for ("turns").

Enrolment is a complete scan: front, left and right are all required, whatever the
liveness setting, and each view is stored as its own template (and photo) on the BB HR
Face Profile. A profile enrolled before complete scans existed is completed at the next
punch whose front frames match it.

Verification matches the front frames against the front template and, when the liveness
check is on, the head turn (a direction the server picked at random) against the stored
template of that same side. The turn must actually show the head rotating that way, which
a printed photo or a still on another screen cannot do.

Guards, in order:
  1. too many failed scans lock face check-in for this employee for 15 minutes,
  2. the liveness challenge is single-use, short-lived and bound to the employee,
  3. every front frame shows exactly one sharp, well-lit, frontal face, all the same person,
  4. the turn frames show that same face rotated each requested way,
  5. the front frames match the enrolled front template (cosine >= threshold),
  6. the turn matches the enrolled template of that side (cosine >= threshold - POSE_SLACK).
"""

import json
import secrets

import frappe
from frappe import _
from frappe.utils import cint, now_datetime

from bb_academy_hrms.utils import face as engine
from bb_academy_hrms.utils import permissions as perm
from bb_academy_hrms.utils.settings import get_settings

PROFILE = "BB HR Face Profile"
CHALLENGE_TTL = 180
LOCKOUT_SECONDS = 15 * 60
MAX_FRONT, MAX_TURN = 3, 6
SAME_SCAN_MIN = 0.5  # front frames of one scan must agree at least this much
TURN_SAME_FACE_MIN = 0.3  # pose change lowers similarity, so the turn frame gets a looser bar
MIN_TURN = 0.12  # yaw change (eye-widths) that counts as a deliberate head turn
POSE_SLACK = 0.06  # a turn is never at exactly the enrolled angle, so the side template gets a little slack
POSE_SAMPLES = 2  # most-turned usable frames kept per side at enrolment
SIDES = ("left", "right")
ADAPT_MARGIN = 0.12  # a match this far above threshold is added to the template
MAX_ADAPTIVE = 5


def _challenge_key(token):
	return f"bbhr:face_challenge:{token}"


def _failure_key(employee):
	return f"bbhr:face_failures:{employee}"


def _profile(employee):
	name = frappe.db.exists(PROFILE, {"employee": employee})
	return frappe.get_doc(PROFILE, name) if name else None


def _samples(profile):
	"""The stored templates, or None when the profile needs re-enrolling.

	dict(enrolled=[front embeddings], adaptive=[front embeddings], poses={"left": [...], "right": [...]})
	"""
	if not profile or profile.model_version != engine.MODEL_VERSION:
		return None
	try:
		data = json.loads(profile.embeddings or "{}")
	except ValueError:
		return None
	if not data.get("enrolled"):
		return None
	poses = data.get("poses") or {}
	return {
		"enrolled": data["enrolled"],
		"adaptive": data.get("adaptive") or [],
		"poses": {side: poses[side] for side in SIDES if poses.get(side)},
	}


def _is_complete(samples):
	return bool(samples) and all(samples["poses"].get(side) for side in SIDES)


def _dump(samples):
	return json.dumps(
		{"enrolled": samples["enrolled"], "adaptive": samples["adaptive"], "poses": samples["poses"]}
	)


def _round(embedding):
	return [round(v, 6) for v in embedding]


def is_enrolled(employee):
	return _samples(_profile(employee)) is not None


def status_for(employee, settings=None):
	settings = settings or get_settings()
	return {
		"enabled": bool(settings.face_verification),
		"liveness": bool(settings.face_liveness),
		"enrolled": bool(settings.face_verification) and is_enrolled(employee),
		"complete": bool(settings.face_verification) and _is_complete(_samples(_profile(employee))),
	}


def _required_turns(employee, settings):
	"""Which head turns the next scan must show, in order."""
	samples = _samples(_profile(employee))
	if not _is_complete(samples):  # enrolling, or completing an older front-only enrolment
		return list(SIDES) if secrets.randbelow(2) else list(reversed(SIDES))
	return [secrets.choice(SIDES)] if settings.face_liveness else []


def _check_lockout(employee, settings):
	if cint(frappe.cache.get_value(_failure_key(employee), expires=True)) >= settings.face_max_failures:
		frappe.throw(
			_(
				"Too many face scans did not match. Face check-in is paused for 15 minutes; ask HR if you need help."
			),
			title=_("Face Check Locked"),
			exc=frappe.PermissionError,
		)


def _record_failure(employee):
	key = _failure_key(employee)
	frappe.cache.set_value(
		key, cint(frappe.cache.get_value(key, expires=True)) + 1, expires_in_sec=LOCKOUT_SECONDS
	)


def _fail(message, employee=None, title=None):
	"""Refuse the scan. Passing `employee` counts it towards the lockout (identity/liveness failures only)."""
	if employee:
		_record_failure(employee)
	frappe.throw(message, title=title or _("Face Not Verified"))


# ------------------------------------------------------------------- endpoints
@frappe.whitelist(methods=["POST"])
def challenge():
	"""Start a scan: which way to turn, and a one-time token to send back with the punch."""
	emp = perm.require_employee()
	settings = get_settings()
	if not settings.face_verification:
		return {"enabled": False}
	_check_lockout(emp.name, settings)
	token = secrets.token_urlsafe(24)
	turns = _required_turns(emp.name, settings)
	frappe.cache.set_value(
		_challenge_key(token), {"employee": emp.name, "turns": turns}, expires_in_sec=CHALLENGE_TTL
	)
	return {
		"enabled": True,
		"token": token,
		"turns": turns,
		"direction": turns[0] if turns else None,  # clients that predate complete scans
		"liveness": bool(turns),
		"enrolled": is_enrolled(emp.name),
		"complete": _is_complete(_samples(_profile(emp.name))),
		"expires_in": CHALLENGE_TTL,
	}


# ------------------------------------------------------------ used by punch()
def _parse(payload):
	if isinstance(payload, str):
		try:
			payload = json.loads(payload)
		except ValueError:
			payload = None
	if not isinstance(payload, dict):
		frappe.throw(
			_("A face scan is required to check in. Allow camera access and scan your face."),
			title=_("Face Scan Required"),
		)
	front, turns = payload.get("front"), payload.get("turns")
	if turns is None and isinstance(payload.get("turn"), list):
		turns = {"": payload["turn"]}  # older client: one turn, in the direction it was given
	turns = turns or {}
	if (
		not isinstance(front, list)
		or not front
		or not isinstance(turns, dict)
		or not all(isinstance(v, list) for v in turns.values())
	):
		frappe.throw(_("The face scan was incomplete. Please scan again."), title=_("Face Scan Required"))
	return (
		str(payload.get("token") or ""),
		front[:MAX_FRONT],
		{str(k): v[:MAX_TURN] for k, v in turns.items()},
	)


def _consume_challenge(token, employee):
	"""The turns the challenge asked for. Single use."""
	key = _challenge_key(token)
	data = frappe.cache.get_value(key, expires=True) if token else None
	frappe.cache.delete_value(key)
	if not data or data.get("employee") != employee:
		frappe.throw(_("The face scan expired. Please scan again."), title=_("Scan Expired"))
	return data.get("turns") or []


def _analyse(content, require_frontal):
	try:
		return engine.analyse(content, require_frontal=require_frontal)
	except engine.FaceError as e:
		frappe.throw(str(e), title=_("Face Not Verified"))
	except Exception:
		frappe.log_error(title="BB HR: face engine failed")
		frappe.throw(
			_("Face verification is not available on the server right now. Please tell HR."),
			title=_("Face Check Unavailable"),
		)


def _check_turn(emp, side, raws, fronts, probe):
	"""The usable frames of one head turn, most turned first. Fails unless the head really turned that way."""
	from bb_academy_hrms.api.attendance import _decode_photo

	base_yaw = sum(f["yaw"] for f in fronts) / len(fronts)
	sign = -1 if side == "left" else 1  # frames are mirrored: your left is image left
	turned = []
	for raw in raws:
		try:
			content, ext = _decode_photo(raw)
			face = engine.analyse(content, require_frontal=False)
		except engine.FaceError:
			continue  # a frame mid-turn may be blurry or partly out of view; others may be fine
		except Exception:
			frappe.log_error(title="BB HR: face engine failed")
			continue
		face["amount"] = sign * (face["yaw"] - base_yaw)
		face["photo"] = (content, ext)
		turned.append(face)
	turned.sort(key=lambda f: f["amount"], reverse=True)
	frappe.logger("bbhr_face").info(
		{
			"employee": emp.name,
			"direction": side,
			"base_yaw": round(base_yaw, 3),
			"turn_frames": len(raws),
			"usable": len(turned),
			"yaws": [round(f["yaw"], 3) for f in turned],
			"turn": round(turned[0]["amount"], 3) if turned else None,
		}
	)
	if not turned:
		_fail(
			_(
				"We lost sight of your face while you turned. Keep your face inside the circle and turn slowly."
			),
			emp.name,
		)
	if turned[0]["amount"] < MIN_TURN:
		_fail(
			_("We didn't see you turn your head to the {0}. Scan again and turn slowly when asked.").format(
				_("left") if side == "left" else _("right")
			),
			emp.name,
		)
	turned = [f for f in turned if f["amount"] >= MIN_TURN]
	if engine.cosine(turned[0]["embedding"], probe) < TURN_SAME_FACE_MIN:
		_fail(_("A different face appeared while you turned. Please scan again."), emp.name)
	return [f for f in turned if engine.cosine(f["embedding"], probe) >= TURN_SAME_FACE_MIN]


def verify_scan(emp, payload, settings=None):
	"""Check a punch's face scan against the employee's enrolment, enrolling on first use.

	Returns dict(status="Enrolled"|"Verified", score, photo=(bytes, ext)). Throws when refused.
	"""
	from bb_academy_hrms.api.attendance import _decode_photo

	settings = settings or get_settings()
	_check_lockout(emp.name, settings)
	token, front_raw, turns_raw = _parse(payload)
	required = _consume_challenge(token, emp.name)
	if "" in turns_raw and len(required) == 1:
		turns_raw[required[0]] = turns_raw.pop("")
	if any(not turns_raw.get(side) for side in required):
		frappe.throw(
			_("The face scan was incomplete. Reload the page and scan again."), title=_("Face Scan Required")
		)

	front_files = [_decode_photo(f) for f in front_raw]
	fronts = [_analyse(content, require_frontal=True) for content, _ext in front_files]
	embeddings = [f["embedding"] for f in fronts]
	for i in range(len(embeddings)):
		for j in range(i + 1, len(embeddings)):
			if engine.cosine(embeddings[i], embeddings[j]) < SAME_SCAN_MIN:
				_fail(
					_(
						"Your face changed during the scan. Hold the phone steady and keep only yourself in view."
					),
					emp.name,
				)
	probe = engine.centroid(embeddings)
	turned = {side: _check_turn(emp, side, turns_raw[side], fronts, probe) for side in required}

	profile = _profile(emp.name)
	samples = _samples(profile)
	if samples is None:
		if not all(side in turned for side in SIDES):
			# the profile was deleted after this scan's challenge was issued
			frappe.throw(_("Your face needs to be set up again. Please scan again."), title=_("Scan Expired"))
		_enroll(emp, profile, embeddings, front_files[0], turned)
		return {"status": "Enrolled", "score": None, "photo": front_files[0]}

	score = engine.cosine(probe, engine.centroid(samples["enrolled"] + samples["adaptive"]))
	if score < settings.face_threshold:
		_fail(
			_(
				"Your face does not match the face enrolled for {0}. Try again in good light, or ask HR to reset your face enrolment."
			).format(emp.employee_name),
			emp.name,
			title=_("Face Not Matching"),
		)

	pose_scores = []
	for side, frames in turned.items():
		if not samples["poses"].get(side):
			continue
		template = engine.centroid(samples["poses"][side])
		pose_score = max(engine.cosine(f["embedding"], template) for f in frames)
		pose_scores.append(pose_score)
		if pose_score < settings.face_threshold - POSE_SLACK:
			_fail(
				_(
					"Your face turned to the {0} does not match the one enrolled for {1}. Try again in good light, or ask HR to reset your face enrolment."
				).format(_("left") if side == "left" else _("right"), emp.employee_name),
				emp.name,
				title=_("Face Not Matching"),
			)

	updates = {}
	if not _is_complete(samples) and all(side in turned for side in SIDES):
		# enrolled before complete scans: this matching scan fills in the side views
		samples["poses"] = _pose_templates(turned)
		_attach_pose_photos(emp, profile, turned, updates)
		updates["complete_scan"] = 1

	if score >= settings.face_threshold + ADAPT_MARGIN:
		# follow slow changes (beard, glasses, ageing) only from confident matches
		samples["adaptive"] = [*samples["adaptive"], _round(probe)][-MAX_ADAPTIVE:]
	profile.db_set(
		{
			**updates,
			"embeddings": _dump(samples),
			"samples": _count(samples),
			"last_verified_on": now_datetime(),
			"last_score": round(score, 3),
			"last_pose_score": round(min(pose_scores), 3) if pose_scores else None,
			"verified_count": cint(profile.verified_count) + 1,
		},
		update_modified=False,
	)
	frappe.cache.delete_value(_failure_key(emp.name))
	return {"status": "Verified", "score": round(score, 3), "photo": front_files[0]}


def _pose_templates(turned):
	return {side: [_round(f["embedding"]) for f in turned[side][:POSE_SAMPLES]] for side in SIDES}


def _count(samples):
	return len(samples["enrolled"]) + len(samples["adaptive"]) + sum(map(len, samples["poses"].values()))


def _attach(emp, profile, field, photo, suffix=""):
	content, ext = photo
	file = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": f"bbhr-face-{emp.name}{suffix}.{ext}",
			"content": content,
			"is_private": 1,
			"attached_to_doctype": PROFILE,
			"attached_to_name": profile.name,
			"attached_to_field": field,
		}
	)
	file.flags.ignore_permissions = True
	file.insert()
	return file.file_url


def _attach_pose_photos(emp, profile, turned, updates):
	for side in SIDES:
		updates[f"{side}_photo"] = _attach(emp, profile, f"{side}_photo", turned[side][0]["photo"], f"-{side}")


def _enroll(emp, profile, embeddings, photo, turned):
	samples = {"enrolled": [_round(e) for e in embeddings], "adaptive": [], "poses": _pose_templates(turned)}
	if profile:  # stale model version or unreadable data: start over on the same record
		profile.delete(ignore_permissions=True)
	profile = frappe.new_doc(PROFILE)
	profile.employee = emp.name
	profile.employee_name = emp.employee_name
	profile.enrolled_on = now_datetime()
	profile.model_version = engine.MODEL_VERSION
	profile.samples = _count(samples)
	profile.embeddings = _dump(samples)
	profile.complete_scan = 1
	profile.flags.ignore_permissions = True
	profile.insert()

	updates = {"enrollment_photo": _attach(emp, profile, "enrollment_photo", photo)}
	_attach_pose_photos(emp, profile, turned, updates)
	profile.db_set(updates, update_modified=False)
	frappe.cache.delete_value(_failure_key(emp.name))
