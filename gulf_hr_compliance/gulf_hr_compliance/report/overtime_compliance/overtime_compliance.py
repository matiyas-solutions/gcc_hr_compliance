# Copyright (c) 2026, Matiyas Solutions LLP
# For license information, please see license.txt

"""Overtime hours per employee and month against the country limits. Hours come from
Additional Salary (Overtime Hours) and, on HRMS 16, Overtime Slips."""

import frappe
from frappe import _
from frappe.utils import flt, getdate, today

from gulf_hr_compliance.compliance.overtime import limit_breaches
from gulf_hr_compliance.compliance.utils import get_country_rule_for_company


def execute(filters=None):
	filters = frappe._dict(filters or {})
	year = int(filters.year or getdate(today()).year)
	start, end = f"{year}-01-01", f"{year}-12-31"
	args = {"start": start, "end": end, "company": filters.company or "", "employee": filters.employee or ""}

	# (employee, month) -> {"hours", "days": [daily hours], ...}
	rows = {}

	def add(employee, employee_name, company, on, hours, days):
		key = (employee, str(on)[:7])
		r = rows.setdefault(key, {"employee": employee, "employee_name": employee_name, "company": company,
								  "month": str(on)[:7], "hours": 0.0, "days": []})
		r["hours"] += flt(hours)
		r["days"] += days

	for a in frappe.db.sql(
		"""select employee, employee_name, company, payroll_date, gulf_overtime_hours as hours, gulf_overtime_days as days
		from `tabAdditional Salary`
		where docstatus = 1 and gulf_overtime_hours > 0 and payroll_date between %(start)s and %(end)s
			and (%(company)s = '' or company = %(company)s) and (%(employee)s = '' or employee = %(employee)s)""",
		args,
		as_dict=True,
	):
		n = max(int(a.days or 1), 1)
		add(a.employee, a.employee_name, a.company, a.payroll_date, a.hours, [flt(a.hours) / n] * n)

	if frappe.db.exists("DocType", "Overtime Slip"):
		for d in frappe.db.sql(
			"""select s.employee, s.employee_name, s.company, d.date, d.overtime_duration as hours
			from `tabOvertime Details` d join `tabOvertime Slip` s on s.name = d.parent
			where s.docstatus = 1 and d.date between %(start)s and %(end)s
				and (%(company)s = '' or s.company = %(company)s) and (%(employee)s = '' or s.employee = %(employee)s)""",
			args,
			as_dict=True,
		):
			add(d.employee, d.employee_name, d.company, d.date, d.hours, [flt(d.hours)])

	data = []
	year_to_date = {}
	for key in sorted(rows, key=lambda k: (k[0], k[1])):
		r = rows[key]
		rule = get_country_rule_for_company(r["company"])
		year_to_date[r["employee"]] = year_to_date.get(r["employee"], 0) + r["hours"]
		breaches = limit_breaches(r["days"], year_to_date[r["employee"]], rule.as_dict()) if rule else []
		data.append(
			{
				**{k: r[k] for k in ("employee", "employee_name", "company", "month")},
				"hours": flt(r["hours"], 2),
				"days_worked": len(r["days"]),
				"max_day": flt(max(r["days"]) if r["days"] else 0, 2),
				"day_limit": flt(rule.max_overtime_hours_per_day) or None if rule else None,  # blank = no limit
				"year_to_date": flt(year_to_date[r["employee"]], 2),
				"year_limit": flt(rule.max_overtime_hours_per_year) or None if rule else None,
				"status": "Over Limit" if breaches else "Within Limits",
				"detail": "; ".join(breaches),
			}
		)
	return get_columns(), data


def get_columns():
	return [
		{"label": _("Employee"), "fieldname": "employee", "fieldtype": "Link", "options": "Employee", "width": 130},
		{"label": _("Employee Name"), "fieldname": "employee_name", "fieldtype": "Data", "width": 160},
		{"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 160},
		{"label": _("Month"), "fieldname": "month", "fieldtype": "Data", "width": 80},
		{"label": _("Overtime Hours"), "fieldname": "hours", "fieldtype": "Float", "precision": 2, "width": 115},
		{"label": _("Days"), "fieldname": "days_worked", "fieldtype": "Int", "width": 60},
		{"label": _("Busiest Day (h)"), "fieldname": "max_day", "fieldtype": "Float", "precision": 2, "width": 110},
		{"label": _("Daily Limit (h)"), "fieldname": "day_limit", "fieldtype": "Float", "precision": 1, "width": 105},
		{"label": _("Year to Date (h)"), "fieldname": "year_to_date", "fieldtype": "Float", "precision": 2, "width": 115},
		{"label": _("Annual Limit (h)"), "fieldname": "year_limit", "fieldtype": "Float", "precision": 0, "width": 110},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 110},
		{"label": _("Detail"), "fieldname": "detail", "fieldtype": "Data", "width": 320},
	]
