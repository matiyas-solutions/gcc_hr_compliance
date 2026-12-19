# Copyright (c) 2026, Matiyas Solutions LLP
# For license information, please see license.txt

"""Weekly working time per employee from submitted Attendance: overtime above the legal week,
days over the daily maximum, Ramadan days over the reduced hours, and runs without a rest day."""

from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import getdate

from gcc_hr_compliance.compliance.utils import get_country_rule_for_company
from gcc_hr_compliance.compliance.working_hours import longest_run, weekly_summary


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rule = get_country_rule_for_company(filters.company)
	if not rule:
		frappe.throw(_("No enabled GCC Country Rule for the country of Company {0}").format(filters.company))
	settings = frappe.get_cached_doc("GCC HR Settings")
	ramadan = (getdate(settings.ramadan_start), getdate(settings.ramadan_end)) if settings.ramadan_start and settings.ramadan_end else None

	rows = frappe.get_all(
		"Attendance",
		filters={
			"company": filters.company,
			"docstatus": 1,
			"status": ("in", ["Present", "Half Day", "Work From Home"]),
			"attendance_date": ("between", [filters.from_date, filters.to_date]),
			**({"employee": filters.employee} if filters.employee else {}),
		},
		fields=["employee", "employee_name", "attendance_date", "working_hours"],
		order_by="employee, attendance_date",
	)
	by_employee = {}
	for r in rows:
		by_employee.setdefault((r.employee, r.employee_name), []).append((getdate(r.attendance_date), r.working_hours))
	ramadan_ok = set(frappe.get_all("Employee", {"company": filters.company, "gcc_ramadan_hours": 1}, pluck="name"))

	data = []
	for (employee, name), days in by_employee.items():
		run, run_end = longest_run([d for d, _h in days])
		for week in weekly_summary(days, rule.as_dict(), ramadan if employee in ramadan_ok else None):
			if run >= 7 and week["week_start"] <= run_end < week["week_start"] + timedelta(days=7):
				week["issues"] = "; ".join(filter(None, [week["issues"], _("Worked {0} days in a row: no weekly rest day").format(run)]))
			week["longest_run"] = run
			if filters.only_issues and not week["issues"]:
				continue
			data.append({"employee": employee, "employee_name": name, **week})
	return get_columns(), data


def get_columns():
	return [
		{"label": _("Employee"), "fieldname": "employee", "fieldtype": "Link", "options": "Employee", "width": 130},
		{"label": _("Employee Name"), "fieldname": "employee_name", "fieldtype": "Data", "width": 160},
		{"label": _("Week Starting"), "fieldname": "week_start", "fieldtype": "Date", "width": 110},
		{"label": _("Issues"), "fieldname": "issues", "fieldtype": "Data", "width": 380},
		{"label": _("Days Worked"), "fieldname": "days_worked", "fieldtype": "Int", "width": 100},
		{"label": _("Hours"), "fieldname": "hours", "fieldtype": "Float", "precision": 2, "width": 80},
		{"label": _("Overtime Hours"), "fieldname": "overtime_hours", "fieldtype": "Float", "precision": 2, "width": 110},
		{"label": _("Days over Max"), "fieldname": "days_over_cap", "fieldtype": "Int", "width": 105},
		{"label": _("Ramadan Days over"), "fieldname": "ramadan_days_over", "fieldtype": "Int", "width": 125},
		{"label": _("Longest Run in Period"), "fieldname": "longest_run", "fieldtype": "Int", "width": 125},
	]
