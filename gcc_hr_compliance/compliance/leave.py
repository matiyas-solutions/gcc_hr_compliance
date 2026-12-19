"""Sick leave tiers: split one sick leave across the country's full / partial / unpaid tiers in order."""

from datetime import timedelta

SICK_PREFIX = "Sick Leave"


def allocate_tiers(total_days: float, tiers: list[tuple[str, float | None]]) -> list[tuple[str, float]]:
	"""Days per tier, using each tier's remaining balance in order (None = unlimited). The last
	tier takes whatever is left even beyond its balance, so the leave is never cut short. Pure function."""
	out, left = [], float(total_days)
	for i, (name, balance) in enumerate(tiers):
		if left <= 0:
			break
		last = i == len(tiers) - 1
		take = left if (balance is None or last) else min(left, max(float(balance), 0))
		if take > 0:
			out.append((name, take))
			left -= take
	return out


def sick_tiers(rule_doc) -> list:
	return [r for r in rule_doc.statutory_leaves if (r.leave_type_name or "").startswith(SICK_PREFIX)]


def split_sick_leave(values: dict) -> list[str]:
	"""Create consecutive draft Leave Applications, one per sick leave tier, for the period in
	`values` (the Leave Application form, saved or not). A saved draft is replaced by the split."""
	import frappe
	from frappe import _
	from frappe.utils import getdate
	from hrms.hr.doctype.leave_application.leave_application import get_leave_balance_on, get_number_of_leave_days

	from gcc_hr_compliance.compliance.utils import get_country_rule_for_company

	values = frappe._dict(values)
	original = values.name if values.name and frappe.db.exists("Leave Application", values.name) else None
	if original and frappe.db.get_value("Leave Application", original, "docstatus") != 0:
		frappe.throw(_("Only a draft Leave Application can be split"))
	company = values.company or frappe.db.get_value("Employee", values.employee, "company")
	rule = get_country_rule_for_company(company)
	tiers = [t for t in sick_tiers(rule) if frappe.db.exists("Leave Type", t.leave_type_name)] if rule else []
	if values.leave_type not in [t.leave_type_name for t in tiers]:
		frappe.throw(_("{0} is not one of the sick leave tiers of the GCC Country Rule").format(values.leave_type))

	start, end = getdate(values.from_date), getdate(values.to_date)
	balances = [
		(t.leave_type_name, None if t.is_lwp else get_leave_balance_on(values.employee, t.leave_type_name, start)) for t in tiers
	]
	total = get_number_of_leave_days(values.employee, tiers[0].leave_type_name, start, end)
	parts = allocate_tiers(total, balances)

	ranges, cur = [], start
	for i, (leave_type, days) in enumerate(parts):
		to = end
		if i < len(parts) - 1:  # extend day by day until this tier's days are covered
			to = cur
			while to < end and get_number_of_leave_days(values.employee, leave_type, cur, to) < days:
				to += timedelta(days=1)
		ranges.append((leave_type, cur, to))
		cur = to + timedelta(days=1)
		if cur > end:
			break

	if original:  # removed first so the new applications do not overlap it; a failure rolls back both
		frappe.get_doc("Leave Application", original).check_permission("delete")
		frappe.delete_doc("Leave Application", original)
	names = []
	for leave_type, from_date, to_date in ranges:
		doc = frappe.get_doc(
			{
				"doctype": "Leave Application",
				"employee": values.employee,
				"company": company,
				"leave_type": leave_type,
				"from_date": from_date,
				"to_date": to_date,
				"leave_approver": values.leave_approver,
				"description": values.description,
				"posting_date": values.posting_date or getdate(),
				"status": "Open",
			}
		)
		doc.check_permission("create")
		names.append(doc.insert().name)
	return names
