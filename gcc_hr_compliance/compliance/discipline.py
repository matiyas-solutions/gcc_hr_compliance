"""Disciplinary actions: statutory time limits and the monthly fine cap from the GCC Country Rule."""

from datetime import date, timedelta

NO_INVESTIGATION = ("Written Notice",)  # minor penalties that need no formal investigation first


def check_action(
	rule: dict,
	discovered_on: date,
	charged_on: date | None,
	investigation_completed_on: date | None,
	penalty_date: date | None,
	penalty: str,
	fine_days: float = 0,
	fines_this_month: float = 0,
) -> tuple[dict, list[str]]:
	"""(deadlines, problems) for one action. Pure function.

	rule keys: discipline_charge_days, discipline_penalty_days, discipline_max_fine_days
	fines_this_month: days' wage already fined in the penalty's month by other actions.
	"""
	deadlines, problems = {}, []
	charge_days = int(rule.get("discipline_charge_days") or 0)
	if charge_days:
		deadlines["charge_deadline"] = discovered_on + timedelta(days=charge_days)
		if charged_on and charged_on > deadlines["charge_deadline"]:
			problems.append(f"Charged {(charged_on - discovered_on).days} days after discovery; the limit is {charge_days} days.")
	penalty_days = int(rule.get("discipline_penalty_days") or 0)
	if penalty_days and investigation_completed_on:
		deadlines["penalty_deadline"] = investigation_completed_on + timedelta(days=penalty_days)
		if penalty_date and penalty_date > deadlines["penalty_deadline"]:
			problems.append(
				f"Penalty decided {(penalty_date - investigation_completed_on).days} days after the investigation; "
				f"the limit is {penalty_days} days."
			)
	if penalty not in NO_INVESTIGATION and penalty_date and not (charged_on and investigation_completed_on):
		problems.append("Charge the employee in writing and complete the investigation before deciding this penalty.")
	cap = float(rule.get("discipline_max_fine_days") or 0)
	if penalty == "Fine" and cap and float(fines_this_month or 0) + float(fine_days or 0) > cap + 1e-9:
		problems.append(
			f"Fines this month would total {float(fines_this_month or 0) + float(fine_days or 0):g} days' wage; "
			f"the limit is {cap:g}."
		)
	return deadlines, problems
