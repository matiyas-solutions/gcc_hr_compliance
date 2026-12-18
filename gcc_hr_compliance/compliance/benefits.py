"""Leave and air-ticket provisions, final settlement rows, and Ramadan hours."""

from datetime import date, timedelta

AIR_TICKET = "Air Ticket"


def air_ticket_accrual(start: date, as_on: date, every_months: int, value: float, unpaid_days: float = 0) -> dict:
	"""Ticket value earned since `start` (last ticket or joining), less unpaid leave, and the next
	due date. Pure function. Unused entitlements keep accruing: a ticket not taken is still owed."""
	if not every_months or as_on < start:
		return {"accrued": 0.0, "next_due": None}
	months = max((as_on - start).days - float(unpaid_days or 0), 0) * 12 / 365
	month, year = start.month - 1 + int(every_months), start.year
	year, month = year + month // 12, month % 12 + 1
	day = min(start.day, 28 if month == 2 else 30 if month in (4, 6, 9, 11) else 31)
	return {"accrued": round(float(value or 0) * months / int(every_months), 2), "next_due": date(year, month, day)}


def unearned_allocation(new_leaves: float, from_date: date, to_date: date, as_on: date) -> float:
	"""Part of an up-front allocation not yet earned on `as_on` (leave accrues evenly over the period). Pure function."""
	total = (to_date - from_date).days + 1
	remaining = min(max((to_date - as_on).days, 0), total)
	return float(new_leaves or 0) * remaining / total if total > 0 else 0.0


def leave_provision(balance_days: float, monthly_wage: float, month_days: float) -> float:
	"""Value of unused leave days at the daily wage. Pure function."""
	return round(max(float(balance_days or 0), 0) * float(monthly_wage or 0) / float(month_days or 30), 2)


# --------------------------------------------------------------------------- frappe


def annual_leave_types(rule_doc) -> list[str]:
	"""Statutory leaves that carry forward and are paid: the annual leave owed on exit."""
	return [r.leave_type_name for r in rule_doc.statutory_leaves if r.is_carry_forward and not r.is_lwp]


def get_leave_balance(employee: str, leave_types: list[str], as_on) -> float:
	"""Leave earned and not taken by `as_on`. Allocations given up front for a whole period are
	counted only for the part already earned; earned-leave types already accrue in HRMS."""
	import frappe
	from frappe.utils import getdate
	from hrms.hr.doctype.leave_application.leave_application import get_leave_balance_on

	as_on, total = getdate(as_on), 0.0
	for lt in leave_types:
		if not frappe.db.exists("Leave Type", lt):
			continue
		total += float(get_leave_balance_on(employee, lt, as_on) or 0)
		if frappe.db.get_value("Leave Type", lt, "is_earned_leave"):
			continue
		alloc = frappe.db.get_value(
			"Leave Allocation",
			{"employee": employee, "leave_type": lt, "docstatus": 1, "from_date": ("<=", as_on), "to_date": (">=", as_on)},
			["new_leaves_allocated", "from_date", "to_date"],
			as_dict=True,
		)
		if alloc:
			total -= unearned_allocation(alloc.new_leaves_allocated, getdate(alloc.from_date), getdate(alloc.to_date), as_on)
	return round(total, 2)


def leave_wage(employee: str, rule_doc, as_on) -> float:
	"""Monthly wage unused leave is valued on, plus the employee's in-kind benefits if the rule says so."""
	import frappe

	wage = _leave_pay_wage(employee, rule_doc, as_on)
	if rule_doc.leave_include_in_kind:
		wage += float(frappe.db.get_value("Employee", employee, "gcc_in_kind_benefits") or 0)
	return wage


def _leave_pay_wage(employee: str, rule_doc, as_on) -> float:
	"""The rule's leave components, else gross regular earnings if ticked, else the gratuity wage base."""
	import frappe

	from gcc_hr_compliance.compliance.gratuity import get_wage_from_last_slip

	if rule_doc.leave_base_components or not rule_doc.leave_wage_gross:
		base = rule_doc.leave_base_components or rule_doc.gratuity_base_components
		return get_wage_from_last_slip(employee, {c.salary_component: c.max_amount for c in base}, as_on)[0]
	_wage, slip = get_wage_from_last_slip(employee, [], as_on)
	if not slip:
		return 0.0
	regular = frappe.get_all(
		"Salary Detail",
		filters={"parent": slip, "parenttype": "Salary Slip", "parentfield": "earnings", "additional_salary": ("is", "not set")},
		pluck="salary_component",
	)
	return get_wage_from_last_slip(employee, regular, as_on)[0]


def get_air_ticket(employee: str, as_on) -> dict | None:
	import frappe
	from frappe.utils import getdate

	emp = frappe.db.get_value(
		"Employee",
		employee,
		["date_of_joining", "gcc_air_ticket_every_months", "gcc_air_ticket_value", "gcc_air_ticket_last_date",
		 "gcc_air_ticket_destination"],
		as_dict=True,
	)
	if not emp or not emp.gcc_air_ticket_every_months or not emp.date_of_joining:
		return None
	from gcc_hr_compliance.compliance.gratuity import get_unpaid_leave_days

	start, as_on = getdate(emp.gcc_air_ticket_last_date or emp.date_of_joining), getdate(as_on)
	unpaid = get_unpaid_leave_days(employee, start, as_on) if as_on >= start else 0
	res = air_ticket_accrual(start, as_on, emp.gcc_air_ticket_every_months, emp.gcc_air_ticket_value, unpaid)
	res.update(start=start, destination=emp.gcc_air_ticket_destination, value=emp.gcc_air_ticket_value)
	return res


def add_settlement_rows(doc, method=None):
	"""Full and Final Statement before_insert: fill the GCC gratuity and unused leave into HRMS's
	Gratuity and Leave Encashment rows (when still empty) and add the unused air ticket."""
	import frappe
	from frappe import _

	from gcc_hr_compliance.compliance.utils import get_country_rule_for_company

	if not doc.relieving_date:
		return

	def put(component, amount, remark):
		row = next((r for r in doc.payables if r.component == component), None)
		if row and row.amount:
			return  # already filled by HRMS or the user
		if not row:
			row = doc.append("payables", {"status": "Unsettled", "component": component})
		row.amount, row.remark = amount, remark

	calc = frappe.db.get_value(
		"GCC Gratuity Calculation",
		{"employee": doc.employee, "docstatus": 1},
		["name", "gratuity_amount", "additional_salary"],
		as_dict=True,
		order_by="relieving_date desc",
	)
	if calc and calc.gratuity_amount and not calc.additional_salary:  # not already paid through a salary slip
		put("Gratuity", calc.gratuity_amount, _("GCC Gratuity Calculation {0}").format(calc.name))

	rule = get_country_rule_for_company(doc.company)
	if rule:
		days = get_leave_balance(doc.employee, annual_leave_types(rule), doc.relieving_date)
		amount = leave_provision(days, leave_wage(doc.employee, rule, doc.relieving_date), rule.month_days_divisor)
		if amount:
			put("Leave Encashment", amount, _("{0} unused annual leave days (GCC HR Compliance)").format(days))

	if not any(r.component == AIR_TICKET for r in doc.payables):
		ticket = get_air_ticket(doc.employee, doc.relieving_date)
		if ticket and ticket["accrued"] > 0:
			doc.append(
				"payables",
				{
					"status": "Unsettled",
					"component": AIR_TICKET,
					"amount": ticket["accrued"],
					"remark": _("Accrued since {0} (GCC HR Compliance). Replace with the actual fare if the contract says so.").format(
						ticket["start"]
					),
				},
			)


def _shift_end(start, hours: float) -> str:
	from frappe.utils import to_timedelta

	end = (to_timedelta(start) + timedelta(hours=float(hours))).total_seconds() % 86400
	return f"{int(end // 3600):02d}:{int(end % 3600 // 60):02d}:00"


def ramadan_shift_type(hours: float, start) -> str:
	import frappe

	name = f"Ramadan {float(hours):g}h"
	if not frappe.db.exists("Shift Type", name):
		frappe.get_doc(
			{"doctype": "Shift Type", "__newname": name, "start_time": start, "end_time": _shift_end(start, hours)}
		).insert()
	return name


def apply_ramadan_hours(settings) -> dict:
	"""Assign a reduced-hours shift for the Ramadan dates to active employees marked for it,
	per company, using the hours in its GCC Country Rule."""
	import frappe
	from frappe import _

	if not (settings.ramadan_start and settings.ramadan_end):
		frappe.throw(_("Set the Ramadan start and end dates first"))
	created, skipped = 0, []
	rules = frappe.get_all("GCC Country Rule", {"enabled": 1, "ramadan_daily_hours": (">", 0)}, ["name", "ramadan_daily_hours"])
	for rule in rules:
		shift = ramadan_shift_type(rule.ramadan_daily_hours, settings.ramadan_shift_start or "09:00:00")
		for company in frappe.get_all("Company", {"country": rule.name}, pluck="name"):
			employees = frappe.get_all("Employee", {"company": company, "status": "Active", "gcc_ramadan_hours": 1}, pluck="name")
			for emp in employees:
				if frappe.db.exists(
					"Shift Assignment",
					{"employee": emp, "shift_type": shift, "start_date": settings.ramadan_start, "docstatus": 1},
				):
					continue
				try:
					frappe.get_doc(
						{
							"doctype": "Shift Assignment",
							"employee": emp,
							"company": company,
							"shift_type": shift,
							"start_date": settings.ramadan_start,
							"end_date": settings.ramadan_end,
						}
					).submit()
					created += 1
				except frappe.ValidationError as e:  # e.g. an overlapping shift; report it and carry on
					frappe.clear_messages()
					skipped.append(f"{emp}: {e}")
	return {"created": created, "skipped": skipped}
