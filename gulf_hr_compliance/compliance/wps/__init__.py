"""Wage Protection System salary file generators.

Each generator is a pure function: (header: dict, rows: list[dict], now: datetime)
-> (file_name, content). Field layouts follow the published UAE (MOHRE SIF), Qatar
(MOL SIF), Oman (CBO WPS) and Saudi (Mudad) templates; banks occasionally add
their own columns, so always validate a first file with your bank.

header keys: employer_id, employer_bank_routing_code, employer_bank_short_name,
	employer_iban, payer_id, employer_reference, from_date, to_date, currency
row keys: employee, employee_name, person_id, residence_id, visa_id,
	bank_routing_code, bank_short_name, iban, start_date, end_date,
	days_in_period, payment_days, leave_days, basic_salary, housing_allowance,
	other_fixed, variable_income, deductions, social_security_deduction,
	fixed_income, net_pay
"""

import csv
import io
from datetime import date, datetime


def _d(value) -> date:
	if isinstance(value, datetime):
		return value.date()
	if isinstance(value, date):
		return value
	return date.fromisoformat(str(value)[:10])


def _amt(value) -> str:
	return f"{float(value or 0):.2f}"


def _num(value) -> str:
	v = float(value or 0)
	return str(int(v)) if v == int(v) else f"{v:g}"


def _csv(rows: list[list]) -> str:
	buf = io.StringIO()
	csv.writer(buf, lineterminator="\r\n").writerows(rows)
	return buf.getvalue()


def _total(rows) -> float:
	return round(sum(float(r.get("net_pay") or 0) for r in rows), 2)


# --------------------------------------------------------------------------- validation

REQUIRED = {
	"UAE SIF": {
		"header": ["employer_id", "employer_bank_routing_code"],
		"row": ["person_id", "bank_routing_code", "iban"],
	},
	"Qatar SIF": {
		"header": ["employer_id", "employer_bank_short_name", "employer_iban"],
		"row": ["residence_id", "bank_short_name", "iban"],
	},
	"Oman WPS CSV": {
		"header": ["employer_id", "employer_bank_short_name", "employer_iban"],
		"row": ["residence_id", "bank_short_name", "iban"],
	},
	"Saudi Mudad CSV": {"header": ["employer_id"], "row": ["residence_id", "iban"]},
	"Generic Bank CSV": {"header": [], "row": ["iban"]},
}


def validate(fmt: str, header: dict, rows: list[dict]) -> list[str]:
	errors = []
	spec = REQUIRED.get(fmt, {"header": [], "row": []})
	for key in spec["header"]:
		if not header.get(key):
			errors.append(f"Employer field '{key}' is required for {fmt}.")
	for r in rows:
		missing = [k for k in spec["row"] if not r.get(k)]
		if missing:
			errors.append(f"{r.get('employee')} ({r.get('employee_name')}): missing {', '.join(missing)}")
		if float(r.get("net_pay") or 0) < 0:
			errors.append(f"{r.get('employee')}: negative net pay")
	if fmt == "UAE SIF":
		if header.get("employer_id") and len(str(header["employer_id"])) != 13:
			errors.append("UAE employer ID (MOHRE establishment no.) should be 13 digits.")
		for r in rows:
			if r.get("person_id") and len(str(r["person_id"])) != 14:
				errors.append(f"{r.get('employee')}: UAE person ID / labour card no. should be 14 digits.")
	return errors


# --------------------------------------------------------------------------- generators


def uae_sif(header: dict, rows: list[dict], now: datetime) -> tuple[str, str]:
	"""MOHRE Salary Information File: EDR lines + one SCR control line."""
	lines = []
	for r in rows:
		lines.append(
			",".join(
				[
					"EDR",
					str(r.get("person_id") or ""),
					str(r.get("bank_routing_code") or ""),
					str(r.get("iban") or ""),
					_d(r.get("start_date") or header["from_date"]).isoformat(),
					_d(r.get("end_date") or header["to_date"]).isoformat(),
					_num(r.get("days_in_period")),
					_amt(r.get("fixed_income")),
					_amt(r.get("variable_income")),
					_num(r.get("leave_days")),
				]
			)
		)
	period_end = _d(header["to_date"])
	lines.append(
		",".join(
			[
				"SCR",
				str(header.get("employer_id") or ""),
				str(header.get("employer_bank_routing_code") or ""),
				now.strftime("%Y-%m-%d"),
				now.strftime("%H%M"),
				period_end.strftime("%m%Y"),
				str(len(rows)),
				_amt(_total(rows)),
				header.get("currency") or "AED",
				str(header.get("employer_reference") or ""),
			]
		)
	)
	name = f"{header.get('employer_id') or 'EMPLOYER'}{now.strftime('%y%m%d%H%M%S')}.SIF"
	return name, "\r\n".join(lines) + "\r\n"


def qatar_sif(header: dict, rows: list[dict], now: datetime) -> tuple[str, str]:
	period_end = _d(header["to_date"])
	out = [
		[
			"Employer EID",
			"File Creation Date",
			"File Creation Time",
			"Payer EID",
			"Payer QID",
			"Payer Bank Short Name",
			"Payer IBAN",
			"Salary Year and Month",
			"Total Salaries",
			"Total records",
			"SIF Version",
		],
		[
			header.get("employer_id") or "",
			now.strftime("%Y%m%d"),
			now.strftime("%H%M"),
			header.get("employer_id") or "",
			header.get("payer_id") or "",
			header.get("employer_bank_short_name") or "",
			header.get("employer_iban") or "",
			period_end.strftime("%Y%m"),
			_amt(_total(rows)),
			len(rows),
			"1",
		],
		[
			"Record Sequence",
			"Employee QID",
			"Employee Visa ID",
			"Employee Name",
			"Employee Bank Short Name",
			"Employee Account",
			"Salary Frequency",
			"Number of Working days",
			"Net Salary",
			"Basic Salary",
			"Extra hours",
			"Extra income",
			"Deductions",
			"Payment Type",
			"Notes / Comments",
		],
	]
	for i, r in enumerate(rows, 1):
		out.append(
			[
				f"{i:06d}",
				r.get("residence_id") or "",
				r.get("visa_id") or "",
				r.get("employee_name") or "",
				r.get("bank_short_name") or "",
				r.get("iban") or "",
				"M",
				_num(r.get("payment_days")),
				_amt(r.get("net_pay")),
				_amt(r.get("basic_salary")),
				"0",
				_amt(float(r.get("housing_allowance") or 0) + float(r.get("other_fixed") or 0) + float(r.get("variable_income") or 0)),
				_amt(r.get("deductions")),
				"Normal Payment",
				"",
			]
		)
	name = (
		f"SIF_{header.get('employer_id') or 'EMPLOYER'}_{header.get('employer_bank_short_name') or 'BANK'}_"
		f"{now.strftime('%Y%m%d')}_{now.strftime('%H%M')}.csv"
	)
	return name, _csv(out)


def oman_wps(header: dict, rows: list[dict], now: datetime) -> tuple[str, str]:
	period_end = _d(header["to_date"])
	out = [
		[
			"Employer CR-NO",
			"Payer CR-NO",
			"Payer Bank Short Name",
			"Payer Account Number",
			"Salary Year",
			"Salary Month",
			"Total Salaries",
			"Number Of Records",
			"Payment Type",
		],
		[
			header.get("employer_id") or "",
			header.get("payer_id") or header.get("employer_id") or "",
			header.get("employer_bank_short_name") or "",
			header.get("employer_iban") or "",
			period_end.strftime("%Y"),
			period_end.strftime("%m"),
			_amt(_total(rows)),
			len(rows),
			"Salary",
		],
		[
			"Employee ID Type",
			"Employee ID",
			"Reference Number",
			"Employee Name",
			"Employee BIC Code",
			"Employee Account",
			"Salary Frequency",
			"Number Of Working days",
			"Net Salary",
			"Basic Salary",
			"Extra Hours",
			"Extra Income",
			"Deductions",
			"Social Security Deductions",
			"Notes / Comments",
		],
	]
	for r in rows:
		out.append(
			[
				"C",
				r.get("residence_id") or "",
				r.get("employee") or "",
				r.get("employee_name") or "",
				r.get("bank_short_name") or "",
				r.get("iban") or "",
				"M",
				_num(r.get("payment_days")),
				_amt(r.get("net_pay")),
				_amt(r.get("basic_salary")),
				"0",
				_amt(float(r.get("housing_allowance") or 0) + float(r.get("other_fixed") or 0) + float(r.get("variable_income") or 0)),
				_amt(float(r.get("deductions") or 0) - float(r.get("social_security_deduction") or 0)),
				_amt(r.get("social_security_deduction")),
				"",
			]
		)
	name = f"WPS_{header.get('employer_id') or 'EMPLOYER'}_{period_end.strftime('%Y%m')}_{now.strftime('%H%M%S')}.csv"
	return name, _csv(out)


def saudi_mudad(header: dict, rows: list[dict], now: datetime) -> tuple[str, str]:
	period_end = _d(header["to_date"])
	out = [
		[
			"Employee Number",
			"National ID / Iqama",
			"Employee Name",
			"Bank Code",
			"IBAN",
			"Basic Salary",
			"Housing Allowance",
			"Other Earnings",
			"Deductions",
			"Net Salary",
			"Payment Days",
		]
	]
	for r in rows:
		out.append(
			[
				r.get("employee") or "",
				r.get("residence_id") or "",
				r.get("employee_name") or "",
				r.get("bank_short_name") or r.get("bank_routing_code") or "",
				r.get("iban") or "",
				_amt(r.get("basic_salary")),
				_amt(r.get("housing_allowance")),
				_amt(float(r.get("other_fixed") or 0) + float(r.get("variable_income") or 0)),
				_amt(r.get("deductions")),
				_amt(r.get("net_pay")),
				_num(r.get("payment_days")),
			]
		)
	name = f"MUDAD_{header.get('employer_id') or 'EMPLOYER'}_{period_end.strftime('%Y%m')}.csv"
	return name, _csv(out)


def generic_csv(header: dict, rows: list[dict], now: datetime) -> tuple[str, str]:
	period_end = _d(header["to_date"])
	out = [
		[
			"Employee",
			"Employee Name",
			"ID Number",
			"Bank",
			"IBAN / Account",
			"Basic",
			"Housing",
			"Other Earnings",
			"Deductions",
			"Net Pay",
			"Currency",
		]
	]
	for r in rows:
		out.append(
			[
				r.get("employee") or "",
				r.get("employee_name") or "",
				r.get("residence_id") or r.get("person_id") or "",
				r.get("bank_short_name") or r.get("bank_routing_code") or "",
				r.get("iban") or "",
				_amt(r.get("basic_salary")),
				_amt(r.get("housing_allowance")),
				_amt(float(r.get("other_fixed") or 0) + float(r.get("variable_income") or 0)),
				_amt(r.get("deductions")),
				_amt(r.get("net_pay")),
				header.get("currency") or "",
			]
		)
	name = f"SALARY_{header.get('employer_id') or 'EMPLOYER'}_{period_end.strftime('%Y%m')}.csv"
	return name, _csv(out)


GENERATORS = {
	"UAE SIF": uae_sif,
	"Qatar SIF": qatar_sif,
	"Oman WPS CSV": oman_wps,
	"Saudi Mudad CSV": saudi_mudad,
	"Generic Bank CSV": generic_csv,
}


def generate(fmt: str, header: dict, rows: list[dict], now: datetime | None = None) -> tuple[str, str]:
	if fmt not in GENERATORS:
		raise ValueError(f"Unknown WPS format: {fmt}")
	return GENERATORS[fmt](header, rows, now or datetime.now())
