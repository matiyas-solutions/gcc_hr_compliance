# Copyright (c) 2026, Matiyas Solutions LLP
# For license information, please see license.txt

"""Accrued end-of-service liability per employee (termination basis), with the
movement since the previous month end — the figure to book as the monthly provision."""

import frappe
from frappe import _
from frappe.utils import flt, get_last_day, getdate, add_months

from gcc_hr_compliance.compliance.gratuity import compute_for_employee
from gcc_hr_compliance.compliance.utils import get_country_rule_for_company


def execute(filters=None):
	filters = frappe._dict(filters or {})
	as_on = getdate(filters.as_on_date or frappe.utils.today())
	previous = get_last_day(add_months(as_on, -1))

	rule = get_country_rule_for_company(filters.company)
	if not rule:
		frappe.throw(_("No enabled GCC Country Rule for the country of Company {0}").format(filters.company))

	data = []
	for emp in get_employees(filters, as_on):
		current = compute_for_employee(emp.name, as_on, rule_doc=rule)
		if not current:
			continue
		prior_amount = 0.0
		if getdate(emp.date_of_joining) <= previous:
			# value last month's service at the current wage so the movement includes wage revisions
			prior = compute_for_employee(emp.name, previous, rule_doc=rule, monthly_wage=current["monthly_wage"])
			prior_amount = prior["result"].amount if prior else 0.0
		res = current["result"]
		data.append(
			{
				"employee": emp.name,
				"employee_name": emp.employee_name,
				"department": emp.department,
				"category": emp.gcc_nationality_category,
				"date_of_joining": emp.date_of_joining,
				"service_years": res.service_years,
				"unpaid_leave_days": current["unpaid_leave_days"],
				"monthly_wage": current["monthly_wage"],
				"provision": res.amount,
				"previous_provision": prior_amount,
				"movement": flt(res.amount - prior_amount, 2),
				"note": res.note,
				"currency": rule.currency,
			}
		)
	return get_columns(), data, None, get_chart(data)


def get_employees(filters, as_on):
	conditions = {"company": filters.company, "date_of_joining": ("<=", as_on)}
	if filters.employee:
		conditions["name"] = filters.employee
	if filters.department:
		conditions["department"] = filters.department
	employees = frappe.get_all(
		"Employee",
		filters=conditions,
		fields=["name", "employee_name", "department", "gcc_nationality_category", "date_of_joining",
				"relieving_date", "status"],
		order_by="name",
	)
	return [
		e for e in employees
		if (e.status == "Active" and not e.relieving_date) or (e.relieving_date and getdate(e.relieving_date) > as_on)
	]


def get_columns():
	return [
		{"label": _("Employee"), "fieldname": "employee", "fieldtype": "Link", "options": "Employee", "width": 130},
		{"label": _("Employee Name"), "fieldname": "employee_name", "fieldtype": "Data", "width": 170},
		{"label": _("Department"), "fieldname": "department", "fieldtype": "Link", "options": "Department", "width": 130},
		{"label": _("Category"), "fieldname": "category", "fieldtype": "Data", "width": 110},
		{"label": _("Joined"), "fieldname": "date_of_joining", "fieldtype": "Date", "width": 100},
		{"label": _("Service (Yrs)"), "fieldname": "service_years", "fieldtype": "Float", "precision": 2, "width": 100},
		{"label": _("Unpaid Leave"), "fieldname": "unpaid_leave_days", "fieldtype": "Float", "width": 100},
		{"label": _("Monthly Wage"), "fieldname": "monthly_wage", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Provision"), "fieldname": "provision", "fieldtype": "Currency", "options": "currency", "width": 130},
		{"label": _("Prev. Month End"), "fieldname": "previous_provision", "fieldtype": "Currency",
		 "options": "currency", "width": 130},
		{"label": _("Movement"), "fieldname": "movement", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Note"), "fieldname": "note", "fieldtype": "Data", "width": 250},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1},
	]


def get_chart(data):
	if not data:
		return None
	by_dept = {}
	for row in data:
		key = row["department"] or _("Not Set")
		by_dept[key] = by_dept.get(key, 0) + flt(row["provision"])
	return {
		"data": {"labels": list(by_dept), "datasets": [{"name": _("Provision"), "values": list(by_dept.values())}]},
		"type": "bar",
	}
