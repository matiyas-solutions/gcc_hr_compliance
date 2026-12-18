"""Overtime in hours: priced from the GCC Country Rule and checked against the legal limits.

Two entry points share this engine:
- Additional Salary (HRMS 15 and 16): enter Overtime Hours; the amount is calculated.
- Overtime Slip (HRMS 16): hours per day from attendance; the limits are checked on save.
"""

MULTIPLIER_FIELD = {
	"Normal": "overtime_rate",
	"Night": "overtime_rate_night",
	"Rest Day": "overtime_rate_rest_day",
	"Public Holiday": "overtime_rate_public_holiday",
}


def overtime_amount(hours: float, ot_type: str, basic: float, gross: float, rule: dict) -> tuple[float, str]:
	"""(amount, explanation) for `hours` of overtime. Pure function.

	Hourly wage = monthly / 30 / max daily hours. "Basic" and "Gross" pay hours x hourly x
	multiplier; "Gross + Premium on Basic" (KSA Art. 107) pays the hourly wage plus the premium
	on the hourly basic wage.
	"""
	multiplier = float(rule.get(MULTIPLIER_FIELD.get(ot_type, "overtime_rate")) or rule.get("overtime_rate") or 1)
	daily_hours = float(rule.get("max_daily_hours") or 8)
	hourly_basic = basic / 30 / daily_hours
	hourly_gross = gross / 30 / daily_hours
	basis = rule.get("overtime_wage_basis") or "Basic"
	if basis == "Gross + Premium on Basic":
		rate = hourly_gross + hourly_basic * (multiplier - 1)
		how = f"{hourly_gross:.3f} hourly wage + {multiplier - 1:g} x {hourly_basic:.3f} hourly basic"
	else:
		hourly = hourly_gross if basis == "Gross" else hourly_basic
		rate = hourly * multiplier
		how = f"{hourly:.3f} hourly {basis.lower()} x {multiplier:g}"
	amount = round(hours * rate, 3)
	return amount, f"{hours:g} h {ot_type.lower()} overtime x {rate:.3f} ({how}) = {amount:,.3f}"


def limit_breaches(
	day_hours: list[float], year_hours: float, rule: dict, standard_daily_hours: float | None = None
) -> list[str]:
	"""Legal-limit messages. Pure function.

	day_hours: overtime hours on each day being checked (one entry per day).
	year_hours: all overtime hours in the calendar year, including these.
	"""
	out = []
	per_day = float(rule.get("max_overtime_hours_per_day") or 0)
	if per_day:
		over = [h for h in day_hours if h > per_day + 1e-9]
		if over:
			out.append(
				f"{len(over)} day(s) with more than {per_day:g} overtime hours (highest {max(over):g} h)"
			)
	total_cap = float(rule.get("max_total_daily_hours") or 0)
	if total_cap:
		normal = float(standard_daily_hours or rule.get("max_daily_hours") or 8)
		over = [h for h in day_hours if normal + h > total_cap + 1e-9]
		if over:
			out.append(
				f"{len(over)} day(s) above {total_cap:g} working hours in total ({normal:g} normal + overtime)"
			)
	per_year = float(rule.get("max_overtime_hours_per_year") or 0)
	if per_year and year_hours > per_year + 1e-9:
		out.append(f"{year_hours:g} overtime hours this year, above the annual limit of {per_year:g} h")
	return out


def spread(hours: float, days: int) -> list[float]:
	"""Hours worked over several days, assumed evenly spread."""
	days = max(int(days or 1), 1)
	return [hours / days] * days


# --------------------------------------------------------------------------- frappe helpers


def year_overtime_hours(employee: str, on_date, exclude: tuple[str, str] | None = None) -> float:
	"""Submitted overtime hours in the calendar year of `on_date`, from Additional Salary
	(Overtime Hours) and, on HRMS 16, Overtime Slips."""
	import frappe
	from frappe.utils import flt, getdate

	year = getdate(on_date).year
	start, end = f"{year}-01-01", f"{year}-12-31"
	exclude_doctype, exclude_name = exclude or ("", "")

	total = flt(
		frappe.db.sql(
			"""select sum(gcc_overtime_hours) from `tabAdditional Salary`
			where employee = %s and docstatus = 1 and payroll_date between %s and %s and name != %s""",
			(employee, start, end, exclude_name if exclude_doctype == "Additional Salary" else ""),
		)[0][0]
	)
	if frappe.db.exists("DocType", "Overtime Slip"):
		total += flt(
			frappe.db.sql(
				"""select sum(d.overtime_duration) from `tabOvertime Details` d
				join `tabOvertime Slip` s on s.name = d.parent
				where s.employee = %s and s.docstatus = 1 and d.date between %s and %s and s.name != %s""",
				(employee, start, end, exclude_name if exclude_doctype == "Overtime Slip" else ""),
			)[0][0]
		)
	return total


def report_breaches(rule, breaches: list[str], employee_name: str, employee=None, on_date=None):
	import frappe
	from frappe import _

	from gcc_hr_compliance.gcc_hr_compliance.doctype.gcc_compliance_exception.gcc_compliance_exception import approved_exception

	if not breaches:
		return
	action = frappe.db.get_single_value("GCC HR Settings", "overtime_breach_action") or "Warn"
	title = _("Overtime limit ({0}) for {1}").format(rule.name, employee_name)
	exception = employee and approved_exception(employee, "Overtime Limit", on_date)
	if exception:
		breaches = [*breaches, f"{_('Exception')} {exception}"]
	elif action == "Block":
		frappe.throw("<br>".join(breaches), title=title)
	frappe.msgprint("<br>".join(breaches), title=title, indicator="orange")


def monthly_wages(employee: str, on_date) -> tuple[float, float]:
	"""(basic, gross) full-month fixed pay from the latest submitted slip on/before a date."""
	import frappe
	from frappe.utils import flt

	slip = frappe.db.get_value(
		"Salary Slip", {"employee": employee, "docstatus": 1, "start_date": ("<=", on_date)}, "name", order_by="end_date desc"
	)
	if not slip:
		return 0.0, 0.0
	basic = gross = 0.0
	for r in frappe.get_all(
		"Salary Detail",
		filters={"parent": slip, "parentfield": "earnings", "additional_salary": ("is", "not set")},
		fields=["salary_component", "default_amount", "amount"],
	):
		amount = flt(r.default_amount or r.amount)
		gross += amount
		if frappe.get_cached_value("Salary Component", r.salary_component, "gcc_wps_category") == "Basic":
			basic += amount
	return basic, gross


# --------------------------------------------------------------------------- hooks


def ramadan_day_hours(employee: str, rule, on_date) -> float | None:
	"""The country's Ramadan working day when `on_date` falls in the Ramadan dates of GCC HR
	Settings and the employee has Reduced Ramadan Hours ticked; otherwise None."""
	import frappe
	from frappe.utils import getdate

	settings = frappe.get_cached_doc("GCC HR Settings")
	if not (rule.ramadan_daily_hours and settings.ramadan_start and settings.ramadan_end):
		return None
	if not getdate(settings.ramadan_start) <= getdate(on_date) <= getdate(settings.ramadan_end):
		return None
	if not frappe.db.get_value("Employee", employee, "gcc_ramadan_hours"):
		return None
	return float(rule.ramadan_daily_hours)


def apply_overtime_hours(doc, method=None):
	"""Additional Salary.validate: price Overtime Hours and check the limits."""
	import frappe
	from frappe import _
	from frappe.utils import flt, getdate

	from gcc_hr_compliance.compliance.utils import get_country_rule_for_company

	hours = flt(doc.get("gcc_overtime_hours"))
	if not hours or doc.docstatus != 0:
		return
	rule = get_country_rule_for_company(doc.company)
	if not rule:
		return
	on = getdate(doc.payroll_date or doc.from_date)
	basic, gross = monthly_wages(doc.employee, on)
	if not (basic or gross):
		frappe.throw(_("No salary slip found for {0} to price overtime hours; enter the amount instead").format(doc.employee))

	doc.amount, doc.gcc_overtime_calculation = overtime_amount(
		hours, doc.gcc_overtime_type or "Normal", basic, gross, rule.as_dict()
	)
	normal_day = ramadan_day_hours(doc.employee, rule, on)
	if normal_day:
		doc.gcc_overtime_calculation += _(
			"\nRamadan: the normal day is {0} h, so count hours worked beyond {0} h a day as overtime."
		).format(f"{normal_day:g}")
	breaches = limit_breaches(
		spread(hours, doc.get("gcc_overtime_days")),
		year_overtime_hours(doc.employee, on, ("Additional Salary", doc.name)) + hours,
		rule.as_dict(),
		normal_day,
	)
	report_breaches(rule, breaches, doc.employee_name or doc.employee, doc.employee, on)


def validate_overtime_slip(doc, method=None):
	"""Overtime Slip.validate (HRMS 16): check each day and the year against the country limits."""
	from frappe.utils import flt

	from gcc_hr_compliance.compliance.utils import get_country_rule_for_company

	rule = get_country_rule_for_company(doc.company)
	if not rule or not doc.get("overtime_details"):
		return
	day_hours = [flt(d.overtime_duration) for d in doc.overtime_details]
	standard = max((flt(d.standard_working_hours) for d in doc.overtime_details), default=0) or None
	breaches = limit_breaches(
		day_hours,
		year_overtime_hours(doc.employee, doc.end_date, ("Overtime Slip", doc.name)) + sum(day_hours),
		rule.as_dict(),
		standard,
	)
	report_breaches(rule, breaches, doc.employee_name or doc.employee, doc.employee, doc.end_date)
