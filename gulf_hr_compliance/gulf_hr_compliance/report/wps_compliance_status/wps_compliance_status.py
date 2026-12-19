# Copyright (c) 2026, Gulf HR Compliance contributors
# For license information, please see license.txt

"""One row per company and pay period with submitted salary slips: is there a WPS file,
was it submitted on time, and does it cover the required share of wages?"""

import frappe
from frappe import _
from frappe.utils import add_months, flt, getdate, today

from gulf_hr_compliance.compliance.utils import get_country_rule_for_company
from gulf_hr_compliance.compliance.wps_tracking import wps_due_date, wps_status


def execute(filters=None):
	filters = frappe._dict(filters or {})
	from_date = getdate(filters.from_date or add_months(today(), -6))
	to_date = getdate(filters.to_date or today())
	periods = frappe.db.sql(
		"""select company, start_date, max(end_date) as end_date, count(name) as slips,
			sum(if(rounded_total > 0, rounded_total, net_pay)) as wages, currency
		from `tabSalary Slip`
		where docstatus = 1 and start_date >= %(from_date)s and end_date <= %(to_date)s
			and (%(company)s = '' or company = %(company)s)
		group by company, start_date, currency
		order by start_date desc, company""",
		{"from_date": from_date, "to_date": to_date, "company": filters.company or ""},
		as_dict=True,
	)
	data = []
	for p in periods:
		rule = get_country_rule_for_company(p.company)
		files = frappe.get_all(
			"WPS Payroll File",
			filters={"company": p.company, "from_date": p.start_date},
			fields=["name", "wps_format", "generated_file", "submitted_on", "total_net_pay", "total_employees"],
			order_by="creation desc",
		)
		due = wps_due_date(getdate(p.end_date), rule.wps_due_days) if rule else None
		in_files = sum(flt(f.total_net_pay) for f in files)
		submitted = [getdate(f.submitted_on) for f in files if f.submitted_on]
		status = wps_status(due, any(f.generated_file for f in files), max(submitted) if submitted else None, getdate(today()))
		if not files:
			status = "Overdue" if due and getdate(today()) > due else "No WPS File"
		covered = flt(in_files * 100.0 / flt(p.wages), 2) if p.wages else 0
		required = flt(rule.wps_min_paid_percent) if rule else 0
		data.append(
			{
				"company": p.company,
				"period": p.start_date,
				"slips": p.slips,
				"wages": p.wages,
				"currency": p.currency,
				"wps_file": files[0].name if files else None,
				"format": files[0].wps_format if files else None,
				"due_date": due,
				"submitted_on": max(submitted) if submitted else None,
				"days_late": (max(submitted) - due).days if submitted and due and max(submitted) > due else 0,
				"covered": covered,
				"required": required,
				"status": status if not (required and covered < required and files) else f"{status} (below {required:g}%)",
			}
		)
	return get_columns(), data


def get_columns():
	return [
		{"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 170},
		{"label": _("Period"), "fieldname": "period", "fieldtype": "Date", "width": 95},
		{"label": _("Slips"), "fieldname": "slips", "fieldtype": "Int", "width": 60},
		{"label": _("Net Wages"), "fieldname": "wages", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("WPS File"), "fieldname": "wps_file", "fieldtype": "Link", "options": "WPS Payroll File", "width": 140},
		{"label": _("Format"), "fieldname": "format", "fieldtype": "Data", "width": 120},
		{"label": _("Due Date"), "fieldname": "due_date", "fieldtype": "Date", "width": 95},
		{"label": _("Submitted On"), "fieldname": "submitted_on", "fieldtype": "Date", "width": 100},
		{"label": _("Days Late"), "fieldname": "days_late", "fieldtype": "Int", "width": 80},
		{"label": _("Wages Covered %"), "fieldname": "covered", "fieldtype": "Percent", "width": 110},
		{"label": _("Required %"), "fieldname": "required", "fieldtype": "Percent", "width": 90},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 150},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1},
	]
