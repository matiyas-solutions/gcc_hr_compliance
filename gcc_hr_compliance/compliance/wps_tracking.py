"""WPS deadline tracking: due dates, submission status, coverage and HR alerts."""

from datetime import date, timedelta


def wps_due_date(period_end: date, due_days: int | None) -> date | None:
	"""Deadline for a pay period, `due_days` after its last day (e.g. UAE 1 = the 1st)."""
	if not due_days:
		return None
	return period_end + timedelta(days=int(due_days))


def wps_status(due: date | None, generated: bool, submitted_on: date | None, today: date) -> str:
	"""Draft / Generated / Submitted / Submitted Late / Overdue. Pure function."""
	if submitted_on:
		return "Submitted Late" if due and submitted_on > due else "Submitted"
	if due and today > due:
		return "Overdue"
	return "Generated" if generated else "Draft"


# --------------------------------------------------------------------------- frappe


def period_net_pay(company: str, from_date, to_date) -> float:
	import frappe

	return float(
		frappe.db.sql(
			"""select coalesce(sum(if(rounded_total > 0, rounded_total, net_pay)), 0) from `tabSalary Slip`
			where company = %s and docstatus = 1 and start_date >= %s and end_date <= %s""",
			(company, from_date, to_date),
		)[0][0]
	)


def pending_periods(today: date | None = None):
	"""(company, rule, start, end, due) for pay periods with submitted slips but no submitted WPS file."""
	import frappe
	from frappe.utils import getdate

	from gcc_hr_compliance.compliance.utils import get_country_rule_for_company

	today = today or getdate()
	rows = frappe.db.sql(
		"""select company, start_date, max(end_date) as end_date from `tabSalary Slip`
		where docstatus = 1 and end_date >= %s group by company, start_date""",
		(today - timedelta(days=120),),
		as_dict=True,
	)
	for r in rows:
		rule = get_country_rule_for_company(r.company)
		if not rule or not rule.wps_due_days:
			continue
		submitted = frappe.db.exists(
			"WPS Payroll File",
			{"company": r.company, "from_date": r.start_date, "submitted_on": ("is", "set")},
		)
		if submitted:
			continue
		yield r.company, rule, r.start_date, r.end_date, wps_due_date(getdate(r.end_date), rule.wps_due_days)


def send_wps_deadline_alerts():
	"""Daily: e-mail HR about WPS files due soon or overdue; refresh file statuses."""
	import frappe
	from frappe.utils import getdate
	from frappe.utils.user import get_users_with_role

	today = getdate()
	for name in frappe.get_all("WPS Payroll File", {"submission_status": ("in", ["Draft", "Generated"])}, pluck="name"):
		doc = frappe.get_doc("WPS Payroll File", name)
		status = wps_status(getdate(doc.due_date) if doc.due_date else None, bool(doc.generated_file), None, today)
		if status != doc.submission_status:
			doc.db_set("submission_status", status, update_modified=False)

	role = frappe.db.get_single_value("GCC HR Settings", "notify_role") or "HR Manager"
	recipients = [u for u in get_users_with_role(role) if u != "Administrator"]
	lines = []
	for company, rule, start, end, due in pending_periods(today):
		days_left = (due - today).days
		if days_left < 0:
			lines.append(f"<li><b>{company}</b> {start:%b %Y}: WPS <b>overdue by {-days_left} day(s)</b> (due {due})</li>")
		elif days_left <= (rule.wps_alert_days_before or 2):
			lines.append(f"<li><b>{company}</b> {start:%b %Y}: WPS due in {days_left} day(s) ({due})</li>")
	if lines and recipients:
		frappe.sendmail(
			recipients=recipients,
			subject=f"WPS deadlines: {len(lines)} pay period(s) need attention",
			message="<p>Salary files not yet submitted to the bank / portal:</p><ul>" + "".join(lines) + "</ul>"
			"<p>Mark <i>Submitted to Bank / Portal On</i> on the WPS Payroll File once filed.</p>",
		)
	# Persist status updates even if sendmail fails; this is a daily scheduled job, not a web request.
	# nosemgrep: frappe-manual-commit
	frappe.db.commit()
