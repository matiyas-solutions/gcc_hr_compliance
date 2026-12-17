# Copyright (c) 2026, Matiyas Solutions LLP
# For license information, please see license.txt

"""Unused annual leave and accrued air tickets per employee, with the movement since the
previous month end — the figures to book as the monthly provisions."""

import frappe
from frappe import _
from frappe.utils import add_months, flt, get_last_day, getdate

from gcc_hr_compliance.compliance.benefits import annual_leave_types, get_air_ticket, get_leave_balance, leave_provision
from gcc_hr_compliance.compliance.gratuity import get_wage_from_last_slip
from gcc_hr_compliance.compliance.utils import get_country_rule_for_company
from gcc_hr_compliance.gcc_hr_compliance.report.gratuity_provision.gratuity_provision import get_employees


def execute(filters=None):
	filters = frappe._dict(filters or {})
	as_on = getdate(filters.as_on_date or frappe.utils.today())
	previous = get_last_day(add_months(as_on, -1))

	rule = get_country_rule_for_company(filters.company)
	if not rule:
		frappe.throw(_("No enabled GCC Country Rule for the country of Company {0}").format(filters.company))
	leave_types = annual_leave_types(rule)
	# shortcut: leave is valued on the gratuity wage base; add a leave-wage table to the rule if a country differs
	components = {c.salary_component: c.max_amount for c in rule.gratuity_base_components}

	data = []
	for emp in get_employees(filters, as_on):
		wage, _slip = get_wage_from_last_slip(emp.name, components, as_on)
		balance = get_leave_balance(emp.name, leave_types, as_on)
		ticket = get_air_ticket(emp.name, as_on)
		leave_amount = leave_provision(balance, wage, rule.month_days_divisor)
		ticket_amount = ticket["accrued"] if ticket else 0.0
		prior = 0.0
		if getdate(emp.date_of_joining) <= previous:  # valued at the current wage, like Gratuity Provision
			prior_ticket = get_air_ticket(emp.name, previous)
			prior = leave_provision(get_leave_balance(emp.name, leave_types, previous), wage, rule.month_days_divisor) + (
				prior_ticket["accrued"] if prior_ticket else 0.0
			)
		if not (balance or ticket_amount or prior):
			continue
		total = flt(leave_amount + ticket_amount, 2)
		data.append(
			{
				"employee": emp.name,
				"employee_name": emp.employee_name,
				"department": emp.department,
				"monthly_wage": wage,
				"leave_balance": balance,
				"leave_provision": leave_amount,
				"ticket_next_due": ticket["next_due"] if ticket else None,
				"ticket_provision": ticket_amount,
				"provision": total,
				"previous_provision": flt(prior, 2),
				"movement": flt(total - prior, 2),
				"currency": rule.currency,
			}
		)
	return get_columns(), data


def get_columns():
	money = {"fieldtype": "Currency", "options": "currency", "width": 120}
	return [
		{"label": _("Employee"), "fieldname": "employee", "fieldtype": "Link", "options": "Employee", "width": 130},
		{"label": _("Employee Name"), "fieldname": "employee_name", "fieldtype": "Data", "width": 170},
		{"label": _("Department"), "fieldname": "department", "fieldtype": "Link", "options": "Department", "width": 130},
		{"label": _("Monthly Wage"), "fieldname": "monthly_wage", **money},
		{"label": _("Unused Leave (Days)"), "fieldname": "leave_balance", "fieldtype": "Float", "precision": 2, "width": 120},
		{"label": _("Leave Provision"), "fieldname": "leave_provision", **money},
		{"label": _("Next Ticket Due"), "fieldname": "ticket_next_due", "fieldtype": "Date", "width": 110},
		{"label": _("Air Ticket Provision"), "fieldname": "ticket_provision", **money},
		{"label": _("Total Provision"), "fieldname": "provision", **money},
		{"label": _("Prev. Month End"), "fieldname": "previous_provision", **money},
		{"label": _("Movement"), "fieldname": "movement", **money},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1},
	]
