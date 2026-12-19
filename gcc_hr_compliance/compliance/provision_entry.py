"""Draft Journal Entry for the movement shown on a provision report."""

import frappe
from frappe import _
from frappe.utils import flt

REPORTS = {
	"Gratuity Provision": "gcc_hr_compliance.gcc_hr_compliance.report.gratuity_provision.gratuity_provision.execute",
	"Leave and Air Ticket Provision": (
		"gcc_hr_compliance.gcc_hr_compliance.report.leave_and_air_ticket_provision.leave_and_air_ticket_provision.execute"
	),
}


@frappe.whitelist()
def make_provision_entry(report, filters, expense_account, provision_account, cost_center=None):
	"""Debit expense / credit provision with the report's total movement (reversed if negative).
	The entry is left in draft for review."""
	frappe.has_permission("Journal Entry", "create", throw=True)
	if report not in REPORTS:
		frappe.throw(_("Unknown provision report {0}").format(report))
	filters = frappe._dict(frappe.parse_json(filters))
	for account in (expense_account, provision_account):
		if frappe.db.get_value("Account", account, "company") != filters.company:
			frappe.throw(_("Account {0} does not belong to Company {1}").format(account, filters.company))
	data = frappe.get_attr(REPORTS[report])(filters)[1]
	amount = flt(sum(flt(r.get("movement")) for r in data), 3)
	if not amount:
		frappe.throw(_("There is no movement to book"))
	debit, credit = (expense_account, provision_account) if amount > 0 else (provision_account, expense_account)
	cost_center = cost_center or frappe.get_cached_value("Company", filters.company, "cost_center")
	je = frappe.get_doc(
		{
			"doctype": "Journal Entry",
			"voucher_type": "Journal Entry",
			"company": filters.company,
			"posting_date": filters.as_on_date,
			"user_remark": _("{0} movement as on {1} (GCC HR Compliance)").format(_(report), filters.as_on_date),
			"accounts": [
				{"account": debit, "debit_in_account_currency": abs(amount), "cost_center": cost_center},
				{"account": credit, "credit_in_account_currency": abs(amount), "cost_center": cost_center},
			],
		}
	).insert()
	return je.name
