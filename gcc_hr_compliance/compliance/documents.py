"""Employee document (passport, residence permit, work permit, ...) expiry tracking."""

from gcc_hr_compliance.compliance.utils import parse_day_list


def document_status(expiry_date, today, is_active: bool, window_days: int) -> tuple[str, int | None]:
	"""(status, days_to_expiry). Pure function; dates are datetime.date."""
	if not is_active:
		return "Inactive", None
	if not expiry_date:
		return "No Expiry", None
	days = (expiry_date - today).days
	if days < 0:
		return "Expired", days
	if days <= window_days:
		return "Expiring Soon", days
	return "Valid", days


# shortcut: tabular Islamic calendar, can differ by a day or two from Umm al-Qura (the official
# KSA calendar), so a Hijri date typed from an Iqama is converted but should be checked
def _hijri_jd(y: int, m: int, d: int) -> int:
	return d + -(-59 * (m - 1) // 2) + (y - 1) * 354 + (3 + 11 * y) // 30 + 1948439


def hijri_to_gregorian(y: int, m: int, d: int):
	from datetime import date

	if not (1 <= m <= 12 and 1 <= d <= 30 and y > 0):
		raise ValueError("invalid Hijri date")
	return date.fromordinal(_hijri_jd(y, m, d) - 1721425)


def gregorian_to_hijri(day) -> tuple[int, int, int]:
	jd = day.toordinal() + 1721425
	y = (30 * (jd - 1948440) + 10646) // 10631
	m = min(12, -(-2 * (jd - 29 - _hijri_jd(y, 1, 1)) // 59) + 1)
	return y, m, jd - _hijri_jd(y, m, 1) + 1


def reminder_due(days_to_expiry: int | None, reminder_days: list[int]) -> bool:
	return days_to_expiry is not None and days_to_expiry in reminder_days


# --------------------------------------------------------------------------- frappe


def get_reminder_days(document_type: str | None = None) -> list[int]:
	import frappe

	days = None
	if document_type:
		days = frappe.get_cached_value("GCC Document Type", document_type, "reminder_days")
	return parse_day_list(days or frappe.db.get_single_value("GCC HR Settings", "reminder_days") or "60,30,7,0")


def update_status(doc):
	from frappe.utils import getdate, today

	window = max(get_reminder_days(doc.document_type) or [30])
	doc.status, doc.days_to_expiry = document_status(
		getdate(doc.expiry_date) if doc.expiry_date else None, getdate(today()), bool(doc.is_active), window
	)


def process_document_expiry():
	"""Daily: refresh statuses and send reminders."""
	import frappe
	from frappe.utils import today

	settings = frappe.get_cached_doc("GCC HR Settings")
	docs = frappe.get_all(
		"Employee Compliance Document",
		filters={"is_active": 1, "expiry_date": ("is", "set")},
		pluck="name",
	)
	for name in docs:
		doc = frappe.get_doc("Employee Compliance Document", name)
		old = (doc.status, doc.days_to_expiry)
		update_status(doc)
		if (doc.status, doc.days_to_expiry) != old:
			doc.db_set({"status": doc.status, "days_to_expiry": doc.days_to_expiry}, update_modified=False)

		if (
			settings.enable_document_reminders
			and str(doc.last_reminder_on or "") != today()
			and reminder_due(doc.days_to_expiry, get_reminder_days(doc.document_type))
		):
			send_reminder(doc, settings)
			doc.db_set("last_reminder_on", today(), update_modified=False)
	# Persist status/reminder updates even if a later iteration's sendmail fails;
	# this is a daily scheduled job, not a web request.
	frappe.db.commit()  # nosemgrep: frappe-manual-commit


def get_recipients(doc, settings) -> list[str]:
	import frappe
	from frappe.utils.user import get_users_with_role

	recipients = set()
	if settings.notify_employee:
		emp = frappe.db.get_value(
			"Employee", doc.employee, ["user_id", "prefered_email", "company_email", "personal_email"], as_dict=True
		)
		if emp:
			email = emp.prefered_email or emp.company_email or emp.user_id or emp.personal_email
			if email:
				recipients.add(email)
	if settings.notify_role:
		recipients.update(get_users_with_role(settings.notify_role))
	if settings.notify_email:
		recipients.add(settings.notify_email)
	recipients.discard("Administrator")
	return sorted(recipients)


def send_reminder(doc, settings):
	import frappe
	from frappe import _

	recipients = get_recipients(doc, settings)
	if not recipients:
		return
	if doc.days_to_expiry < 0:
		when = _("expired {0} day(s) ago").format(abs(doc.days_to_expiry))
	elif doc.days_to_expiry == 0:
		when = _("expires today")
	else:
		when = _("expires in {0} day(s)").format(doc.days_to_expiry)
	subject = _("{0} of {1} {2}").format(doc.document_type, doc.employee_name, when)
	message = _(
		"<p>The <b>{0}</b> (No. {1}) of <b>{2}</b> ({3}) {4} on <b>{5}</b>.</p>"
		"<p>Please arrange the renewal and update the record.</p>"
	).format(
		doc.document_type,
		doc.document_number or "-",
		doc.employee_name,
		doc.employee,
		when,
		frappe.utils.formatdate(doc.expiry_date),
	)
	frappe.sendmail(
		recipients=recipients,
		subject=subject,
		message=message,
		reference_doctype=doc.doctype,
		reference_name=doc.name,
	)
