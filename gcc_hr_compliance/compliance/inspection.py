"""Inspection pack: one PDF per company with the app's compliance reports, for a labour inspection."""

import frappe
from frappe import _
from frappe.utils import add_months, getdate, today

REPORT_MODULE = "gcc_hr_compliance.gcc_hr_compliance.report.{0}.{0}.execute"
MAX_ROWS = 60  # keep the pack readable; the full lists are in the reports


def report_section(title: str, report: str, filters: dict, hide: tuple = ()) -> dict:
	"""Columns and rows of one of the app's reports, formatted for the pack."""
	result = frappe.get_attr(REPORT_MODULE.format(report))(frappe._dict(filters))
	columns = [c for c in result[0] if not c.get("hidden") and c["fieldname"] not in hide]
	rows = [
		[frappe.format(r.get(c["fieldname"]), {**c, "options": None} if c.get("fieldtype") == "Currency" else c) for c in columns]
		for r in result[1][:MAX_ROWS]
	]
	return {"title": title, "headers": [c["label"] for c in columns], "rows": rows, "more": max(len(result[1]) - MAX_ROWS, 0)}


@frappe.whitelist()
def download_inspection_pack(company: str):
	frappe.only_for(("HR Manager", "System Manager"))
	from frappe.utils.pdf import get_pdf

	from gcc_hr_compliance.compliance.utils import get_country_rule_for_company

	if not get_country_rule_for_company(company):
		frappe.throw(_("No enabled GCC Country Rule for the country of Company {0}").format(company))
	on = getdate(today())
	employees = frappe.get_all(
		"Employee",
		{"company": company, "status": "Active"},
		["gcc_nationality_category", "gcc_contract_registered"],
	)
	counts = {}
	for e in employees:
		counts[e.gcc_nationality_category or _("Not set")] = counts.get(e.gcc_nationality_category or _("Not set"), 0) + 1
	registered = sum(1 for e in employees if e.gcc_contract_registered)
	open_discipline = frappe.db.count("GCC Disciplinary Action", {"company": company, "docstatus": 0})

	sections = [
		report_section(_("Wage Protection (last 6 months)"), "wps_compliance_status",
					   {"company": company, "from_date": add_months(on, -6), "to_date": on}),
		report_section(_("Nationalisation"), "nationalization_ratio", {"company": company, "as_on_date": on, "group_by": "Company"}),
		report_section(_("Documents expired or expiring within 60 days"), "expiring_employee_documents",
					   {"company": company, "report_type": "Expiring Documents", "days": 60, "include_expired": 1}),
		report_section(_("Missing mandatory documents"), "expiring_employee_documents",
					   {"company": company, "report_type": "Missing Mandatory Documents"}),
		report_section(_("Overtime against legal limits ({0})").format(on.year), "overtime_compliance",
					   {"company": company, "year": on.year}),
		report_section(_("Working-time issues (last 3 months)"), "working_hours_compliance",
					   {"company": company, "from_date": add_months(on, -3), "to_date": on, "only_issues": 1}),
	]
	html = frappe.render_template(
		"gcc_hr_compliance/templates/inspection_pack.html",
		{
			"company": frappe.get_doc("Company", company),
			"on": frappe.utils.formatdate(on),
			"counts": counts,
			"headcount": len(employees),
			"registered": registered,
			"open_discipline": open_discipline,
			"sections": sections,
		},
	)
	frappe.local.response.filename = f"Inspection Pack - {company} - {on}.pdf"
	frappe.local.response.filecontent = get_pdf(html, {"orientation": "Landscape"})
	frappe.local.response.type = "pdf"
