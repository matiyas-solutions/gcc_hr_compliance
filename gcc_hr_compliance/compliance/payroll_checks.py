"""Salary slip compliance checks: statutory minimum wage and deduction limits."""

from gcc_hr_compliance.compliance.utils import category_matches


def _active(row: dict, on_date) -> bool:
	on = str(on_date)[:10] if on_date else None
	if on and row.get("from_date") and str(row["from_date"])[:10] > on:
		return False
	if on and row.get("to_date") and str(row["to_date"])[:10] < on:
		return False
	return True


def minimum_wage_breaches(gross: float, basic: float, rules: list[dict], category: str | None, on_date=None) -> list[dict]:
	"""Minimum-wage rules the wage falls below. Pure function.

	gross / basic are full-month contractual amounts (no overtime or one-off pay).
	"""
	out = []
	for rule in rules:
		if not _active(rule, on_date) or not category_matches(rule.get("applies_to"), category):
			continue
		wage = basic if rule.get("wage_basis") == "Basic" else gross
		minimum = float(rule.get("min_amount") or 0)
		if minimum and wage < minimum:
			out.append(
				{
					"message": f"{rule.get('wage_basis') or 'Gross'} wage {wage:,.2f} is below the minimum of "
					f"{minimum:,.2f} for {rule.get('applies_to')}" + (f" ({rule['notes']})" if rule.get("notes") else ""),
					"block": rule.get("action") == "Block",
				}
			)
	return out


def deduction_breach(gross: float, deductions: float, max_percent: float | None) -> str | None:
	if not max_percent or not gross:
		return None
	share = deductions * 100.0 / gross
	if share > float(max_percent):
		return f"Deductions are {share:.1f}% of gross pay, above the {float(max_percent):g}% limit"
	return None


# --------------------------------------------------------------------------- salary slip hook


def validate_salary_slip(doc, method=None):
	import frappe
	from frappe import _
	from frappe.utils import flt

	from gcc_hr_compliance.compliance.social_insurance import wage_by_category
	from gcc_hr_compliance.compliance.utils import get_country_rule_for_company, get_employee_category
	from gcc_hr_compliance.gcc_hr_compliance.doctype.gcc_compliance_exception.gcc_compliance_exception import approved_exception

	if doc.docstatus != 0:
		return
	rule = get_country_rule_for_company(doc.company)
	if not rule:
		return

	gross = sum(flt(r.default_amount or r.amount) for r in doc.earnings if not r.additional_salary)
	basic = wage_by_category(doc, "Basic")
	warnings = []
	blocks = []
	exception = approved_exception(doc.employee, "Minimum Wage", doc.end_date)
	for b in minimum_wage_breaches(
		gross, basic, [r.as_dict() for r in rule.minimum_wage_rules], get_employee_category(doc.employee, doc.company), doc.end_date
	):
		if exception:  # an approved exception turns a block into a warning that names it
			b = {"message": f"{b['message']} ({_('Exception')} {exception})", "block": False}
		(blocks if b["block"] else warnings).append(b["message"])

	statutory = {r.salary_component for r in rule.social_insurance_rules if r.salary_component}
	other_deductions = sum(flt(d.amount) for d in doc.deductions if d.salary_component not in statutory)
	msg = deduction_breach(flt(doc.gross_pay), other_deductions + flt(doc.get("total_loan_repayment")), rule.max_deduction_percent)
	if msg:
		exception = approved_exception(doc.employee, "Deduction Limit", doc.end_date)
		warnings.append(f"{msg} ({_('Exception')} {exception})" if exception else msg)

	if blocks:
		frappe.throw("<br>".join(blocks), title=_("Minimum wage not met"))
	doc.gcc_compliance_warnings = "\n".join(warnings)
	if warnings:
		frappe.msgprint("<br>".join(warnings), title=_("Compliance warning for {0}").format(doc.employee_name), indicator="orange", alert=len(warnings) == 1)
