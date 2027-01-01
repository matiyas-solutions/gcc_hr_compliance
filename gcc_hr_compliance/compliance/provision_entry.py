"""Draft Journal Entry for the amount shown on a provision or government fees report."""

import frappe
from frappe import _
from frappe.utils import flt

_REPORT = "gcc_hr_compliance.gcc_hr_compliance.report.{0}.{0}.execute"
# report -> (execute path, column holding the amount to book)
REPORTS = {
	"Gratuity Provision": (_REPORT.format("gratuity_provision"), "movement"),
	"Leave and Air Ticket Provision": (_REPORT.format("leave_and_air_ticket_provision"), "movement"),
	# a month of fees is an accrual: expense debited, payable credited
	"Government Fees Forecast": (_REPORT.format("government_fees_forecast"), "monthly"),
}


@frappe.whitelist()
def make_provision_entry(report, filters, expense_account, provision_account, cost_center=None):
	"""Debit expense / credit provision with the report's total movement (reversed if negative).
	The entry is left in draft for review."""
	frappe.has_permission("Journal Entry", "create", throw=True)
	if report not in REPORTS:
		frappe.throw(_("Unknown provision report {0}").format(report))
	filters = frappe._dict(frappe.parse_json(filters))
	if not filters.company:
		frappe.throw(_("Select a Company"))
	for account in (expense_account, provision_account):
		if frappe.db.get_value("Account", account, "company") != filters.company:
			frappe.throw(_("Account {0} does not belong to Company {1}").format(account, filters.company))
	path, column = REPORTS[report]
	data = frappe.get_attr(path)(filters)[1]
	amount = flt(sum(flt(r.get(column)) for r in data), 3)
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
