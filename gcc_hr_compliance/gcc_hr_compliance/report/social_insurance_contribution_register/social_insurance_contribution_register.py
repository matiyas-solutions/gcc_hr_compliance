# Copyright (c) 2026, Matiyas Solutions LLP
# For license information, please see license.txt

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
	"""The register as a filing file, one row per employee and month, in the column layout and
	file type set on the company's GCC Country Rule (a standard CSV layout when none is set)."""
	from gcc_hr_compliance.compliance.si_filing import build_rows, write_file
	from gcc_hr_compliance.compliance.utils import get_country_rule_for_company

	frappe.only_for(("HR Manager", "HR User", "System Manager"))
	filters = frappe._dict(frappe.parse_json(filters))
	if not filters.company:
		frappe.throw(_("Select a Company: each authority takes its own file"))
	rule = get_country_rule_for_company(filters.company)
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
	currency = rows[0].currency if rows else (rule.currency if rule else None)
	places = 3 if currency in ("KWD", "BHD", "OMR") else 2  # the GCC's three-decimal currencies
	records = []
	for r in rows:
		emp = ids.get(r.employee) or frappe._dict()
		records.append(
			{
				"Employer No": employer_no,
				"Scheme": r.gcc_si_scheme,
				"Period (YYYY-MM)": r.start_date.strftime("%Y-%m"),
				"Period (MM/YYYY)": r.start_date.strftime("%m/%Y"),
				"Insurance No": r.social_insurance_no or "",
				"National / Residence ID": emp.gcc_residence_id or "",
				"Employee Name": r.employee_name,
				"Nationality": emp.gcc_nationality or "",
				"Category": r.gcc_si_category,
				"Contributory Wage": flt(r.gcc_si_base, places),
				"Employee Share": flt(r.gcc_si_employee_contribution, places),
				"Employer Share": flt(r.gcc_si_employer_contribution, places),
				"Total": flt(r.total, places),
			}
		)
	columns = [c.as_dict() for c in rule.si_filing_columns] if rule else None
	file_type = (rule.si_filing_file_type if rule else None) or "CSV"
	header, data = build_rows(records, columns)
	scheme = (rows[0].gcc_si_scheme if rows else "contributions").replace(" ", "_")
	frappe.response["filename"] = f"{scheme}-{frappe.scrub(filters.company)}-{filters.from_date}.{'xlsx' if file_type == 'Excel' else 'csv'}"
	frappe.response["filecontent"] = write_file(header, data, file_type, places)
	frappe.response["type"] = "download"
