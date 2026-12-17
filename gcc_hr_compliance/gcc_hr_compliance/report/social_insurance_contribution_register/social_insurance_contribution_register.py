# Copyright (c) 2026, Matiyas Solutions LLP
# For license information, please see license.txt

import csv
import io

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = frappe._dict(filters or {})
	conditions = {
		"docstatus": 1,
		"start_date": (">=", filters.from_date),
		"end_date": ("<=", filters.to_date),
		"gcc_si_base": (">", 0),
	}
	if filters.company:
		conditions["company"] = filters.company
	if filters.category:
		conditions["gcc_si_category"] = filters.category
	if filters.employee:
		conditions["employee"] = filters.employee

	slips = frappe.get_all(
		"Salary Slip",
		filters=conditions,
		fields=["name", "employee", "employee_name", "start_date", "end_date", "currency",
				"gcc_si_scheme", "gcc_si_category", "gcc_si_base", "gcc_si_employee_contribution",
				"gcc_si_employer_contribution", "gcc_si_breakdown"],
		order_by="employee, start_date",
	)
	social_no = dict(
		frappe.get_all(
			"Employee",
			filters={"name": ("in", list({s.employee for s in slips}))},
			fields=["name", "gcc_social_insurance_no"],
			as_list=True,
		)
	)
	for s in slips:
		s.social_insurance_no = social_no.get(s.employee)
		s.total = flt(s.gcc_si_employee_contribution) + flt(s.gcc_si_employer_contribution)
	return get_columns(), slips


def get_columns():
	return [
		{"label": _("Salary Slip"), "fieldname": "name", "fieldtype": "Link", "options": "Salary Slip", "width": 160},
		{"label": _("Employee"), "fieldname": "employee", "fieldtype": "Link", "options": "Employee", "width": 120},
		{"label": _("Employee Name"), "fieldname": "employee_name", "fieldtype": "Data", "width": 160},
		{"label": _("Insurance No."), "fieldname": "social_insurance_no", "fieldtype": "Data", "width": 120},
		{"label": _("Period Start"), "fieldname": "start_date", "fieldtype": "Date", "width": 100},
		{"label": _("Scheme"), "fieldname": "gcc_si_scheme", "fieldtype": "Data", "width": 80},
		{"label": _("Category"), "fieldname": "gcc_si_category", "fieldtype": "Data", "width": 110},
		{"label": _("Contributory Wage"), "fieldname": "gcc_si_base", "fieldtype": "Currency", "options": "currency", "width": 130},
		{"label": _("Employee Share"), "fieldname": "gcc_si_employee_contribution", "fieldtype": "Currency",
		 "options": "currency", "width": 120},
		{"label": _("Employer Share"), "fieldname": "gcc_si_employer_contribution", "fieldtype": "Currency",
		 "options": "currency", "width": 120},
		{"label": _("Total"), "fieldname": "total", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Breakdown"), "fieldname": "gcc_si_breakdown", "fieldtype": "Data", "width": 300},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1},
	]


@frappe.whitelist()
def download_filing_file(filters):
	"""The register as a contribution-return CSV, one row per employee and month, for the
	authority's portal (GOSI, GPSSA, SIO, SPF, PIFSS). Confirm the column layout with the authority."""
	frappe.only_for(("HR Manager", "HR User", "System Manager"))
	filters = frappe._dict(frappe.parse_json(filters))
	if not filters.company:
		frappe.throw(_("Select a Company: each authority takes its own file"))
	_columns, rows = execute(filters)
	ids = {
		e.name: e
		for e in frappe.get_all(
			"Employee",
			filters={"name": ("in", list({r.employee for r in rows}))},
			fields=["name", "gcc_residence_id", "gcc_nationality"],
		)
	}
	employer_no = frappe.db.get_value("Company", filters.company, "gcc_social_insurance_employer_no") or ""
	out = io.StringIO()
	writer = csv.writer(out)
	writer.writerow(["Employer No", "Scheme", "Period", "Insurance No", "National / Residence ID", "Employee Name",
					 "Nationality", "Category", "Contributory Wage", "Employee Share", "Employer Share", "Total"])
	for r in rows:
		emp = ids.get(r.employee) or frappe._dict()
		places = 3 if r.currency in ("KWD", "BHD", "OMR") else 2  # the GCC's three-decimal currencies
		writer.writerow([employer_no, r.gcc_si_scheme, r.start_date.strftime("%Y-%m"), r.social_insurance_no or "",
						 emp.gcc_residence_id or "", r.employee_name, emp.gcc_nationality or "", r.gcc_si_category]
						+ [f"{flt(v, places):.{places}f}" for v in (r.gcc_si_base, r.gcc_si_employee_contribution,
																   r.gcc_si_employer_contribution, r.total)])
	scheme = (rows[0].gcc_si_scheme if rows else "contributions").replace(" ", "_")
	frappe.response["filename"] = f"{scheme}-{frappe.scrub(filters.company)}-{filters.from_date}.csv"
	frappe.response["filecontent"] = out.getvalue()
	frappe.response["type"] = "download"
