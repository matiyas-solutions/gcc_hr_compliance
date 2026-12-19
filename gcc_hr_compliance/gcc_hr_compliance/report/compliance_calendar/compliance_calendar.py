# Copyright (c) 2026, Matiyas Solutions LLP
# For license information, please see license.txt

"""Upcoming compliance dates in one list: document expiries, contract and probation ends,
WPS deadlines, air tickets due and Ramadan. Overdue WPS files and tickets are included."""

import frappe
from frappe import _
from frappe.utils import add_days, getdate, today

from gcc_hr_compliance.compliance.benefits import get_air_ticket
from gcc_hr_compliance.compliance.utils import get_country_rule_for_company
from gcc_hr_compliance.compliance.wps_tracking import pending_periods


def execute(filters=None):
	filters = frappe._dict(filters or {})
	start = getdate(filters.from_date or today())
	end = getdate(filters.to_date or add_days(start, 90))
	events = []

	def add(on, event, details, employee=None, company=None, ref_type=None, ref=None):
		events.append(
			{"date": on, "days_left": (getdate(on) - getdate(today())).days, "event": event, "employee": employee,
			 "company": company, "details": details, "reference_type": ref_type, "reference": ref}
		)

	company_filter = {"company": filters.company} if filters.company else {}
	for d in frappe.get_all(
		"Employee Compliance Document",
		{**company_filter, "is_active": 1, "expiry_date": ("between", [start, end])},
		["name", "employee", "company", "document_type", "document_number", "expiry_date"],
	):
		add(d.expiry_date, _("Document Expiry"), f"{d.document_type} {d.document_number or ''}".strip(),
			d.employee, d.company, "Employee Compliance Document", d.name)

	rules = {}
	for e in frappe.get_all(
		"Employee",
		{**company_filter, "status": "Active"},
		["name", "company", "date_of_joining", "final_confirmation_date", "gcc_contract_end_date", "gcc_pay_basis",
		 "gcc_air_ticket_every_months"],
	):
		if e.gcc_contract_end_date and start <= getdate(e.gcc_contract_end_date) <= end:
			add(e.gcc_contract_end_date, _("Contract End"), _("Fixed-term contract ends"), e.name, e.company, "Employee", e.name)
		if e.company not in rules:
			rules[e.company] = get_country_rule_for_company(e.company)
		rule = rules[e.company]
		probation, note = e.final_confirmation_date, _("Confirm or end employment before this date")
		if not probation and rule and e.date_of_joining:
			note = _("Legal maximum probation. Set the Confirmation Date on the Employee for the actual date")
			days = (e.gcc_pay_basis != "Monthly" and rule.max_probation_days_non_monthly) or rule.max_probation_days
			probation = add_days(e.date_of_joining, days) if days else None
		if probation and start <= getdate(probation) <= end:
			add(probation, _("Probation End"), note, e.name, e.company, "Employee", e.name)
		if e.gcc_air_ticket_every_months:
			ticket = get_air_ticket(e.name, end)
			if ticket and ticket["next_due"] and ticket["next_due"] <= end:
				add(ticket["next_due"], _("Air Ticket Due"), _("Ticket to {0}").format(ticket["destination"] or "-"), e.name, e.company, "Employee", e.name)

	for company, _rule, period_start, _period_end, due in pending_periods():
		if due <= end and (not filters.company or company == filters.company):
			add(due, _("WPS Deadline"), _("Salary file for {0}").format(getdate(period_start).strftime("%b %Y")),
				company=company, ref_type="Company", ref=company)

	settings = frappe.get_cached_doc("GCC HR Settings")
	for on, label in ((settings.ramadan_start, _("Ramadan Starts")), (settings.ramadan_end, _("Ramadan Ends"))):
		if on and start <= getdate(on) <= end:
			add(on, label, _("Reduced working hours apply"))

	# final settlements not yet made (overdue ones included)
	for g in frappe.get_all(
		"GCC Gratuity Calculation",
		{**company_filter, "docstatus": 1, "final_settlement_due_date": ("<=", end)},
		["name", "employee", "company", "final_settlement_due_date"],
	):
		if not frappe.db.exists("Full and Final Statement", {"employee": g.employee, "docstatus": 1}):
			add(g.final_settlement_due_date, _("Final Settlement Due"), _("Pay all end-of-service dues"),
				g.employee, g.company, "GCC Gratuity Calculation", g.name)

	# disciplinary time limits still running
	for a in frappe.get_all(
		"GCC Disciplinary Action",
		{**company_filter, "docstatus": 0},
		["name", "employee", "company", "charged_on", "charge_deadline", "penalty_date", "penalty_deadline"],
	):
		if a.charge_deadline and not a.charged_on and getdate(a.charge_deadline) <= end:
			add(a.charge_deadline, _("Disciplinary Deadline"), _("Last day to charge the employee in writing"),
				a.employee, a.company, "GCC Disciplinary Action", a.name)
		if a.penalty_deadline and not a.penalty_date and getdate(a.penalty_deadline) <= end:
			add(a.penalty_deadline, _("Disciplinary Deadline"), _("Last day to decide the penalty"),
				a.employee, a.company, "GCC Disciplinary Action", a.name)

	# holidays: estimated Islamic dates to confirm, and holiday lists running out
	add_holiday_events(add, filters, start, end)

	events.sort(key=lambda r: (getdate(r["date"]), r["event"]))
	return get_columns(), events


def add_holiday_events(add, filters, start, end):
	from gcc_hr_compliance.compliance.holidays import is_estimated

	companies = [
		c for c in frappe.get_all("Company", {"name": filters.company} if filters.company else {}, ["name", "default_holiday_list"])
		if get_country_rule_for_company(c.name)
	]
	lists = {c.default_holiday_list for c in companies if c.default_holiday_list}
	for c in companies:  # next year's lists are usually not assigned yet: match them by company name
		lists |= set(frappe.get_all("Holiday List", {"name": ("like", f"%{c.name}%")}, pluck="name"))
	for h in frappe.get_all(
		"Holiday",
		{"parenttype": "Holiday List", "parent": ("in", list(lists) or [""]), "holiday_date": ("between", [start, end]), "weekly_off": 0},
		["parent", "holiday_date", "description"],
	):
		if is_estimated(h.description):
			add(h.holiday_date, _("Confirm Holiday Date"), frappe.utils.strip_html(h.description), ref_type="Holiday List", ref=h.parent)
	for c in companies:
		if not c.default_holiday_list:
			continue
		to_date = frappe.db.get_value("Holiday List", c.default_holiday_list, "to_date")
		if to_date and start <= getdate(to_date) <= end and not frappe.db.exists(
			"Holiday List", {"from_date": frappe.utils.add_days(to_date, 1)}
		):
			add(to_date, _("Holiday List Ends"), _("Create next year's list (Add Local Holidays) and assign it"),
				company=c.name, ref_type="Holiday List", ref=c.default_holiday_list)


def get_columns():
	return [
		{"label": _("Date"), "fieldname": "date", "fieldtype": "Date", "width": 100},
		{"label": _("Days Left"), "fieldname": "days_left", "fieldtype": "Int", "width": 90},
		{"label": _("Event"), "fieldname": "event", "fieldtype": "Data", "width": 140},
		{"label": _("Employee"), "fieldname": "employee", "fieldtype": "Link", "options": "Employee", "width": 130},
		{"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 170},
		{"label": _("Details"), "fieldname": "details", "fieldtype": "Data", "width": 260},
		{"label": _("Reference Type"), "fieldname": "reference_type", "fieldtype": "Link", "options": "DocType", "hidden": 1},
		{"label": _("Reference"), "fieldname": "reference", "fieldtype": "Dynamic Link", "options": "reference_type", "width": 170},
	]
