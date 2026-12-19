# Copyright (c) 2026, Gulf HR Compliance contributors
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
		"gulf_si_base": (">", 0),
	}
	if filters.company:
		conditions["company"] = filters.company
	if filters.category:
		conditions["gulf_si_category"] = filters.category
	if filters.employee:
		conditions["employee"] = filters.employee

	slips = frappe.get_all(
		"Salary Slip",
		filters=conditions,
		fields=["name", "employee", "employee_name", "start_date", "end_date", "currency",
				"gulf_si_scheme", "gulf_si_category", "gulf_si_base", "gulf_si_employee_contribution",
				"gulf_si_employer_contribution", "gulf_si_breakdown"],
		order_by="employee, start_date",
	)
	social_no = dict(
		frappe.get_all(
			"Employee",
			filters={"name": ("in", list({s.employee for s in slips}))},
			fields=["name", "gulf_social_insurance_no"],
			as_list=True,
		)
	)
	for s in slips:
		s.social_insurance_no = social_no.get(s.employee)
		s.total = flt(s.gulf_si_employee_contribution) + flt(s.gulf_si_employer_contribution)
	return get_columns(), slips


def get_columns():
	return [
		{"label": _("Salary Slip"), "fieldname": "name", "fieldtype": "Link", "options": "Salary Slip", "width": 160},
		{"label": _("Employee"), "fieldname": "employee", "fieldtype": "Link", "options": "Employee", "width": 120},
		{"label": _("Employee Name"), "fieldname": "employee_name", "fieldtype": "Data", "width": 160},
		{"label": _("Insurance No."), "fieldname": "social_insurance_no", "fieldtype": "Data", "width": 120},
		{"label": _("Period Start"), "fieldname": "start_date", "fieldtype": "Date", "width": 100},
		{"label": _("Scheme"), "fieldname": "gulf_si_scheme", "fieldtype": "Data", "width": 80},
		{"label": _("Category"), "fieldname": "gulf_si_category", "fieldtype": "Data", "width": 110},
		{"label": _("Contributory Wage"), "fieldname": "gulf_si_base", "fieldtype": "Currency", "options": "currency", "width": 130},
		{"label": _("Employee Share"), "fieldname": "gulf_si_employee_contribution", "fieldtype": "Currency",
		 "options": "currency", "width": 120},
		{"label": _("Employer Share"), "fieldname": "gulf_si_employer_contribution", "fieldtype": "Currency",
		 "options": "currency", "width": 120},
		{"label": _("Total"), "fieldname": "total", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Breakdown"), "fieldname": "gulf_si_breakdown", "fieldtype": "Data", "width": 300},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1},
	]
