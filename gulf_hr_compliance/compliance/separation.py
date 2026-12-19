"""Separation terms: statutory notice, final-settlement deadline, gratuity treatment."""

from gulf_hr_compliance.compliance.gratuity import FORFEITED, RESIGNATION

EMPLOYEE_ENDS = (
	"Resignation",
	"Resignation - Statutory Exception (Full Entitlement)",
	"Resignation without Required Notice",
)
EMPLOYER_ENDS = ("Termination by Employer", "Retirement")
NO_NOTICE = ("Dismissal - Gratuity Forfeited", "Death", "Disability", "End of Fixed-Term Contract")
WITHOUT_NOTICE = "Resignation without Required Notice"


def initiated_by(reason: str) -> str:
	return "Employee" if reason in EMPLOYEE_ENDS else "Employer"


def separation_terms(rule: dict, reason: str, service_years: float, pay_basis: str = "Monthly") -> dict:
	"""Notice days, final-settlement days and the reason the gratuity engine should use. Pure function.

	rule keys: notice_period_days, employee_notice_days, notice_period_days_senior,
	notice_seniority_years, notice_period_days_non_monthly, final_settlement_days_employer,
	final_settlement_days_employee, forfeit_gratuity_without_notice
	"""
	by = initiated_by(reason)
	if reason in NO_NOTICE or reason == WITHOUT_NOTICE:
		notice = 0
	elif pay_basis != "Monthly" and rule.get("notice_period_days_non_monthly"):
		notice = int(rule["notice_period_days_non_monthly"])
	elif rule.get("notice_seniority_years") and service_years >= float(rule["notice_seniority_years"]) and rule.get(
		"notice_period_days_senior"
	):
		notice = int(rule["notice_period_days_senior"])
	elif by == "Employee":
		notice = int(rule.get("employee_notice_days") or rule.get("notice_period_days") or 0)
	else:
		notice = int(rule.get("notice_period_days") or 0)

	settlement = rule.get("final_settlement_days_employee") if by == "Employee" else None
	settlement = int(settlement or rule.get("final_settlement_days_employer") or 0)

	gratuity_reason = reason
	if reason == WITHOUT_NOTICE:
		gratuity_reason = FORFEITED if rule.get("forfeit_gratuity_without_notice") else RESIGNATION

	return {
		"initiated_by": by,
		"notice_days": notice,
		"settlement_days": settlement,
		"gratuity_reason": gratuity_reason,
	}
