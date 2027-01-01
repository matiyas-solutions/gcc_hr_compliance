"""Working-time checks on attendance: weekly overtime, daily maximum, Ramadan hours and the weekly rest day."""

from datetime import date, timedelta


def daily_cap(rule: dict) -> float:
	"""Most hours allowed in a day including overtime (0 = not checked)."""
	total = float(rule.get("max_total_daily_hours") or 0)
	if total:
		return total
	normal, overtime = float(rule.get("max_daily_hours") or 0), float(rule.get("max_overtime_hours_per_day") or 0)
	return normal + overtime if normal and overtime else 0.0


def longest_run(days: list[date]) -> tuple[int, date | None]:
	"""Longest run of consecutive calendar days worked, and the day it ends. Pure function."""
	best, best_end, run, prev = 0, None, 0, None
	for d in sorted(set(days)):
		run = run + 1 if prev and d - prev == timedelta(days=1) else 1
		if run > best:
			best, best_end = run, d
		prev = d
	return best, best_end


def weekly_summary(
	days: list[tuple[date, float]], rule: dict, ramadan: tuple[date, date] | None = None
) -> list[dict]:
	"""One row per ISO week (Monday start) for one employee. Pure function.

	days: (date worked, hours) — hours 0 when attendance has no check-in times.
	ramadan: (start, end) when the employee works reduced Ramadan hours.
	"""
	cap, weekly = daily_cap(rule), float(rule.get("max_weekly_hours") or 0)
	ramadan_hours = float(rule.get("ramadan_daily_hours") or 0)
	weeks = {}
	for d, hours in days:
		weeks.setdefault(d - timedelta(days=d.weekday()), []).append((d, float(hours or 0)))
	out = []
	for start, rows in sorted(weeks.items()):
		total = sum(h for _d, h in rows)
		over_cap = [d for d, h in rows if cap and h > cap + 1e-9]
		over_ramadan = [
			d for d, h in rows if ramadan and ramadan_hours and ramadan[0] <= d <= ramadan[1] and h > ramadan_hours + 1e-9
		]
		issues = []
		if over_cap:
			issues.append(f"{len(over_cap)} day(s) over the {cap:g} h daily maximum")
		if over_ramadan:
			issues.append(f"{len(over_ramadan)} Ramadan day(s) over {ramadan_hours:g} h: pay the extra as overtime")
		if weekly and total > weekly + 1e-9:
			issues.append(f"{total - weekly:g} h above the {weekly:g} h week: pay as overtime")
		out.append(
			{
				"week_start": start,
				"days_worked": len(rows),
				"hours": round(total, 2),
				"overtime_hours": round(max(total - weekly, 0), 2) if weekly else 0,
				"days_over_cap": len(over_cap),
				"ramadan_days_over": len(over_ramadan),
				"issues": "; ".join(issues),
			}
		)
	return out
