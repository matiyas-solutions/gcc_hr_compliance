"""Wage Protection System salary file generators.

Each generator is a pure function: (header: dict, rows: list[dict], now: datetime)
-> (file_name, content) where content is text, or bytes for Excel formats. Field layouts follow the published UAE (MOHRE SIF), Qatar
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
import re
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal


def _d(value) -> date:
	if isinstance(value, datetime):
		return value.date()
	if isinstance(value, date):
		return value
	return date.fromisoformat(str(value)[:10])


def _amt(value) -> str:
	# half-up like the banks' own tools; float formatting turns 2.675 into 2.67
	return str(Decimal(str(value or 0)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _iban(value) -> str:
	return re.sub(r"\s+", "", str(value or "")).upper()


def uae_iban_error(value) -> str | None:
	"""Why a UAE WPS account is not acceptable: an AE IBAN must pass the mod-97 check; anything
	else must be an alphanumeric account or payroll card number of up to 23 characters."""
	v = _iban(value)
	if v.startswith("AE"):
		if not re.fullmatch(r"AE[0-9]{21}", v) or int(v[4:] + "1014" + v[2:4]) % 97 != 1:
			return "is not a valid 23-character UAE IBAN (check digits fail)"
	elif not re.fullmatch(r"[A-Z0-9]{1,23}", v):
		return "must be a UAE IBAN or an alphanumeric account / payroll card number of up to 23 characters"
	return None


def _num(value) -> str:
	v = float(value or 0)
	return str(int(v)) if v == int(v) else f"{v:g}"


def _amt3(value) -> str:
	return str(Decimal(str(value or 0)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP))


def _extra_income(r: dict) -> float:
	"""Everything paid beyond basic, derived so that Net = Basic + Extra - Deductions holds."""
	return max(float(r.get("net_pay") or 0) - float(r.get("basic_salary") or 0) + float(r.get("deductions") or 0), 0)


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
	"ADCB PROCash SIF": {
		"header": ["employer_id", "employer_bank_routing_code", "employer_iban"],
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
	"Bahrain LMRA Excel": {"header": [], "row": ["residence_id", "iban"]},
	"Kuwait Bank Salary Excel": {"header": ["employer_id"], "row": ["residence_id", "iban"]},
	"Custom Bank Layout": {"header": [], "row": ["iban"]},
	"Generic Bank CSV": {"header": [], "row": ["iban"]},
}


UAE_FORMATS = ("UAE SIF", "ADCB PROCash SIF")
ADCB_ROUTING_CODE = "600310101"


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
	if fmt == "Custom Bank Layout" and not header.get("layout_columns"):
		errors.append("Add the Bank File Columns on the GCC Country Rule first.")
	if fmt == "ADCB PROCash SIF":
		if header.get("employer_bank_routing_code") and str(header["employer_bank_routing_code"]) != ADCB_ROUTING_CODE:
			errors.append(f"Employer bank routing code must be ADCB's {ADCB_ROUTING_CODE}.")
		if header.get("employer_iban") and (_iban(header["employer_iban"])[:2] != "AE" or uae_iban_error(header["employer_iban"])):
			errors.append("Employer IBAN must be the company's ADCB IBAN (a valid AE IBAN).")
		if (header.get("currency") or "AED") != "AED":
			errors.append("ADCB accepts AED only.")
	if fmt == "Qatar SIF":
		for r in rows:
			if float(r.get("basic_salary") or 0) <= 0:
				errors.append(f"{r.get('employee')}: Qatar SIF requires a basic salary above 0")
			code = r.get("deduction_reason_code")
			if code and code not in QATAR_DEDUCTION_CODES:
				errors.append(f"{r.get('employee')}: invalid deduction reason code {code}")
	if fmt == "Oman WPS CSV":
		for r in rows:
			if not float(r.get("net_pay") or 0) and not r.get("notes"):
				errors.append(f"{r.get('employee')}: Oman WPS needs a note when net salary is 0")
	if fmt == "Bahrain LMRA Excel":
		if len(rows) > LMRA_MAX_ROWS:
			errors.append(f"LMRA accepts at most {LMRA_MAX_ROWS} rows per file; filter the employees into several files.")
		for r in rows:
			fixed = float(r.get("net_pay") or 0) - float(r.get("social_allowance") or 0) - float(r.get("variable_income") or 0)
			if fixed < 0:
				errors.append(f"{r.get('employee')}: deductions exceed fixed salary (LMRA nets deductions from Fixed Salary)")
	if fmt in UAE_FORMATS:
		if fmt == "UAE SIF" and not re.fullmatch(r"[A-Za-z0-9 _-]{0,35}", str(header.get("employer_reference") or "")):
			errors.append("Employer reference allows up to 35 letters, digits, spaces, hyphens or underscores.")
		for r in rows:
			problem = r.get("iban") and uae_iban_error(r["iban"])
			if problem:
				errors.append(f"{r.get('employee')}: account {problem}")
			start, end = _d(r.get("start_date") or header["from_date"]), _d(r.get("end_date") or header["to_date"])
			to = _d(header["to_date"])
			if start > end or (end.year, end.month) != (to.year, to.month) or float(r.get("days_in_period") or 0) != (end - start).days + 1:
				errors.append(f"{r.get('employee')}: pay period {start} to {end} must lie in the salary month and match the {_num(r.get('days_in_period'))} days")
			leave, days = float(r.get("leave_days") or 0), float(r.get("days_in_period") or 0)
			if not 0 <= leave <= days or len(_num(leave)) > 4:
				errors.append(f"{r.get('employee')}: unpaid leave days ({_num(leave)}) must be between 0 and the {_num(days)} days of the period and fit 4 characters")
		if header.get("employer_id") and len(str(header["employer_id"])) != 13:
			errors.append("UAE employer ID (MOHRE establishment no.) should be 13 digits.")
		for r in rows:
			if r.get("person_id") and len(str(r["person_id"])) != 14:
				errors.append(f"{r.get('employee')}: UAE person ID / labour card no. should be 14 digits.")
	return errors


# --------------------------------------------------------------------------- generators


def uae_sif(header: dict, rows: list[dict], now: datetime) -> tuple[str, str]:
	"""MOHRE Salary Information File: EDR (+ EVP when variable pay) per employee, SCR last.

	EVP fields: Housing, Conveyance, Medical, Annual Passage, Overtime, All Other,
	Leave Encashment; they add up to the EDR variable income.
	"""
	lines = []
	for r in rows:
		person, routing = str(r.get("person_id") or "").zfill(14), str(r.get("bank_routing_code") or "")
		variable = float(r.get("variable_income") or 0)
		lines.append(
			",".join(
				[
					"EDR",
					person,
					routing,
					_iban(r.get("iban")),
					_d(r.get("start_date") or header["from_date"]).isoformat(),
					_d(r.get("end_date") or header["to_date"]).isoformat(),
					_num(r.get("days_in_period")),
					_amt(r.get("fixed_income")),
					_amt(variable),
					_num(r.get("leave_days")),
				]
			)
		)
		if variable and header.get("include_evp", 1):
			# housing, conveyance, medical, annual passage, overtime, leave encashment, then the rest as Other;
			# each capped at what is left of the variable pay so the EVP line always adds up to the EDR
			left, amounts = variable, {}
			for key in ("evp_housing", "evp_conveyance", "evp_medical", "evp_passage", "overtime_pay", "leave_encashment"):
				amounts[key] = min(float(r.get(key) or 0), left)
				left = max(left - amounts[key], 0)
			lines.append(",".join(["EVP", person, routing] + [_amt(v) for v in (
				amounts["evp_housing"], amounts["evp_conveyance"], amounts["evp_medical"], amounts["evp_passage"],
				amounts["overtime_pay"], left, amounts["leave_encashment"])]))
	period_end = _d(header["to_date"])
	lines.append(
		",".join(
			[
				"SCR",
				str(header.get("employer_id") or "").zfill(13),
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
	name = f"{str(header.get('employer_id') or '').zfill(13)}{now.strftime('%y%m%d%H%M%S')}.SIF"
	return name, "\r\n".join(lines) + "\r\n"


QATAR_DEDUCTION_CODES = {"01", "02", "03", "04", "99"}


def adcb_sif(header: dict, rows: list[dict], now: datetime) -> tuple[str, str]:
	"""ADCB ProCash SIF (ADCB's WPS File Creation guides, with or without EVP): the UAE SIF layout, but
	the SCR ends with the company's ADCB IBAN instead of a reference, and a numeric account / salary
	card number is padded with leading zeros to 23 digits."""
	pad = lambda v: _iban(v).zfill(23) if _iban(v).isdigit() else _iban(v)  # noqa: E731
	rows = [dict(r, iban=pad(r.get("iban"))) for r in rows]
	return uae_sif(dict(header, employer_reference=_iban(header.get("employer_iban"))), rows, now)


def qatar_sif(header: dict, rows: list[dict], now: datetime) -> tuple[str, str]:
	"""Qatar MOL / QCB WPS SIF V1 (CBQ specification): header labels + values, record labels,
	then one record per employee with the V1 allowance and deduction-reason columns."""
	period_end = _d(header["to_date"])
	payer_qid = header.get("payer_id") or ""
	out = [
		["Employer EID", "File Creation Date", "File Creation Time", "Payer EID", "Payer QID",
		 "Payer Bank Short Name", "Payer IBAN", "Salary Year and Month", "Total Salaries", "Total records", "SIF Version"],
		[
			header.get("employer_id") or "",
			now.strftime("%Y%m%d"),
			now.strftime("%H%M"),
			"" if payer_qid else header.get("employer_id") or "",  # Payer EID and Payer QID are exclusive
			payer_qid,
			header.get("employer_bank_short_name") or "",
			header.get("employer_iban") or "",
			period_end.strftime("%Y%m"),
			_amt(_total(rows)),
			len(rows),
			"1",
		],
		["Record Sequence", "Employee QID", "Employee Visa ID", "Employee Name", "Employee Bank Short Name",
		 "Employee Account", "Salary Frequency", "Number of Working days", "Net Salary", "Basic Salary",
		 "Extra hours", "Extra income", "Deductions", "Payment Type", "Notes / Comments", "Housing Allowance",
		 "Food Allowance", "Transportation Allowance", "Over Time Allowance", "Deduction Reason Code",
		 "Extra Field 1", "Extra Field 2"],
	]
	for i, r in enumerate(rows, 1):
		deductions = float(r.get("deductions") or 0)
		code = (r.get("deduction_reason_code") or "99") if deductions else ""
		qid = r.get("residence_id") or ""
		out.append(
			[
				f"{i:06d}",
				qid,
				"" if qid else r.get("visa_id") or "",  # QID or Visa ID, never both
				(r.get("employee_name") or "")[:70],
				r.get("bank_short_name") or "",
				r.get("iban") or "",
				"M",
				_num(r.get("payment_days")),
				_amt(r.get("net_pay")),
				_amt(r.get("basic_salary")),
				"0",
				_amt(_extra_income(r)),
				_amt(deductions),
				"Normal Payment",
				(r.get("notes") or "")[:300],
				_amt(r.get("housing_allowance")),
				_amt(r.get("food_allowance")),
				_amt(r.get("transport_allowance")),
				_amt(r.get("overtime_pay")),
				str(int(code)) if code else "",
				"",
				"",
			]
		)
	name = (
		f"SIF_{header.get('employer_id') or 'EMPLOYER'}_{header.get('employer_bank_short_name') or 'BANK'}_"
		f"{now.strftime('%Y%m%d')}_{now.strftime('%H%M')}.csv"
	)
	return name, _csv(out)


def oman_wps(header: dict, rows: list[dict], now: datetime) -> tuple[str, str]:
	"""Oman MOL / CBO unified WPS CSV: header labels + values, record labels, one row per
	employee. Amounts in 3 decimals; Net = Basic + Extra income - Deductions - Social Security.
	Employees with nothing due stay in the file with net 0 and the reason in Notes."""
	period_end = _d(header["to_date"])
	out = [
		["Employer CR-NO", "Payer CR-NO", "Payer Bank Short Name", "Payer Account Number", "Salary Year",
		 "Salary Month", "Total Salaries", "Number Of Records", "Payment Type"],
		[
			header.get("employer_id") or "",
			header.get("payer_id") or header.get("employer_id") or "",
			header.get("employer_bank_short_name") or "",
			header.get("employer_iban") or "",
			period_end.strftime("%Y"),
			period_end.strftime("%m"),
			_amt3(_total(rows)),
			len(rows),
			"Salary",
		],
		["Employee ID Type", "Employee ID", "Reference Number", "Employee Name", "Employee BIC Code",
		 "Employee Account", "Salary Frequency", "Number Of Working days", "Net Salary", "Basic Salary",
		 "Extra Hours", "Extra Income", "Deductions", "Social Security Deductions", "Notes / Comments"],
	]
	for r in rows:
		social = float(r.get("social_security_deduction") or 0)
		out.append(
			[
				"C",
				r.get("residence_id") or "",
				r.get("employee") or "",
				(r.get("employee_name") or "")[:70],
				r.get("bank_short_name") or "",
				r.get("iban") or "",
				"M",
				_num(r.get("payment_days")),
				_amt3(r.get("net_pay")),
				_amt3(r.get("basic_salary")),
				"0",
				_amt3(_extra_income(r)),
				_amt3(float(r.get("deductions") or 0) - social),
				_amt3(social),
				(r.get("notes") or "")[:300],
			]
		)
	name = (
		f"SIF_{header.get('employer_id') or 'EMPLOYER'}_{header.get('employer_bank_short_name') or 'BANK'}_"
		f"{now.strftime('%Y%m%d')}_{int(header.get('file_sequence') or 1):03d}.csv"
	)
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


LMRA_COLUMNS = [
	"CPR/GCC ID",
	"Worker Name",
	"IBAN/Wallet Number",
	"Currency",
	"Fixed Salary",
	"Social Allowance",
	"Variable Salary BHD",
	"Total Amount BHD",
	"Salary Month",
	"Salary Year",
]
LMRA_MAX_ROWS = 1000


def bahrain_lmra(header: dict, rows: list[dict], now: datetime) -> tuple[str, bytes]:
	"""LMRA enhanced-WPS salary file (template wps-salary-file.xlsx, LMRA Feb 2026).

	One sheet "WPS - Salary File", headers in row 1, no header/trailer records. The CR is
	chosen in the EMS screen, not in the file. LMRA has no deductions column yet: deductions
	(including SIO) are netted from Fixed Salary (LMRA FAQ 51), so
	Fixed + Social Allowance + Variable = Total = net paid.
	"""
	from openpyxl import Workbook

	period_end = _d(header["to_date"])
	wb = Workbook()
	ws = wb.active
	ws.title = "WPS - Salary File"
	ws.append(LMRA_COLUMNS)
	for r in rows:
		net = round(float(r.get("net_pay") or 0), 3)
		social = round(float(r.get("social_allowance") or 0), 3)
		variable = round(float(r.get("variable_income") or 0), 3)
		ws.append(
			[
				str(r.get("residence_id") or ""),
				r.get("employee_name") or "",
				r.get("iban") or "",
				header.get("currency") or "BHD",
				round(net - social - variable, 3),
				social,
				variable,
				net,
				period_end.month,
				period_end.year,
			]
		)
	buf = io.BytesIO()
	wb.save(buf)
	name = f"WPS_Salary_File_{header.get('employer_id') or 'EMPLOYER'}_{period_end.strftime('%Y%m')}.xlsx"
	return name, buf.getvalue()


# bank codes used in ABK's salary sheet (from ABK's "New Salary Transfer" guide), keyed by the
# 4-letter bank code inside a Kuwaiti IBAN (KWkk BBBB ...)
KUWAIT_BANK_CODES = {"NBOK": 1, "GULB": 3, "ABKK": 4, "KFHO": 9, "BBYN": 13}


def kuwait_bank_salary(header: dict, rows: list[dict], now: datetime) -> tuple[str, bytes]:
	"""ABK bulk salary Excel ("Employee_Salary_Details" sheet of ABK's Salary System template):
	company block (name, ABK account, record count, total, hash total) then one row per
	employee: IBAN Number, Employee Name, Civil ID, Type (SAL), Amount (3 decimals), Bank Code.

	The Hash Total is left for the "Validate the Input Data" button of ABK's template. The PAM
	(MOSAL) file number and salary month are entered on ABK's portal when printing the
	salary letter. Bank codes other than NBK, GCC Bank, ABK, KFH and Boubyan must be filled in
	from the template's "Bank Code" sheet. Other Kuwaiti banks use their own layouts.
	"""
	from openpyxl import Workbook

	period_end = _d(header["to_date"])
	total = round(sum(float(r.get("net_pay") or 0) for r in rows), 3)
	wb = Workbook()
	ws = wb.active
	ws.title = "Employee_Salary_Details"
	ws.append(["Company Name", header.get("company_name") or ""])
	ws.append(["Company Account Number with ABK", header.get("employer_iban") or ""])
	ws.append(["Record Count", len(rows)])
	ws.append(["Total Amount", total])
	ws.append(["Hash Total", ""])
	ws.append(["IBAN Number", "Employee Name", "Civil ID", "Type", "Amount", "Bank Code"])
	for r in rows:
		iban = (r.get("iban") or "").replace(" ", "")
		ws.append(
			[
				iban,
				(r.get("employee_name") or "").upper(),  # ABK: block letters, English
				str(r.get("residence_id") or ""),
				"SAL",
				round(float(r.get("net_pay") or 0), 3),
				KUWAIT_BANK_CODES.get(iban[4:8].upper(), ""),
			]
		)
	for row in ws.iter_rows(min_row=7, min_col=5, max_col=5):
		row[0].number_format = "#,##0.000"
	buf = io.BytesIO()
	wb.save(buf)
	name = f"SALARY_{header.get('employer_id') or 'EMPLOYER'}_{period_end.strftime('%Y%m')}.xlsx"
	return name, buf.getvalue()


def custom_bank_layout(header: dict, rows: list[dict], now: datetime) -> tuple[str, str | bytes]:
	"""One row per employee in the column layout set on the GCC Country Rule, for banks whose
	salary template is not built in. shortcut: no header or total block (some banks want one),
	add a fixed first row to the template or build a dedicated format when a bank needs it."""
	from gcc_hr_compliance.compliance.si_filing import build_rows, write_file

	period_end = _d(header["to_date"])
	currency = header.get("currency") or ""
	places = 3 if currency in ("KWD", "BHD", "OMR") else 2
	records = [
		{
			"Employer No": header.get("employer_id") or "",
			"Period (YYYY-MM)": period_end.strftime("%Y-%m"),
			"Period (MM/YYYY)": period_end.strftime("%m/%Y"),
			"Employee ID": r.get("employee") or "",
			"Employee Name": r.get("employee_name") or "",
			"National / Residence ID": str(r.get("residence_id") or r.get("person_id") or ""),
			"IBAN / Account": (r.get("iban") or "").replace(" ", ""),
			"Bank Name / BIC": r.get("bank_short_name") or "",
			"Net Pay": round(float(r.get("net_pay") or 0), places),
			"Currency": currency,
		}
		for r in rows
	]
	file_type = header.get("layout_file_type") or "CSV"
	head, body = build_rows(records, header["layout_columns"])
	name = f"SALARY_{header.get('employer_id') or 'EMPLOYER'}_{period_end.strftime('%Y%m')}.{'xlsx' if file_type == 'Excel' else 'csv'}"
	content = write_file(head, body, file_type, places)
	return name, content if file_type == "Excel" else content.decode("utf-8")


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
	"ADCB PROCash SIF": adcb_sif,
	"Qatar SIF": qatar_sif,
	"Oman WPS CSV": oman_wps,
	"Saudi Mudad CSV": saudi_mudad,
	"Bahrain LMRA Excel": bahrain_lmra,
	"Kuwait Bank Salary Excel": kuwait_bank_salary,
	"Custom Bank Layout": custom_bank_layout,
	"Generic Bank CSV": generic_csv,
}


def generate(fmt: str, header: dict, rows: list[dict], now: datetime | None = None) -> tuple[str, str | bytes]:
	if fmt not in GENERATORS:
		raise ValueError(f"Unknown WPS format: {fmt}")
	return GENERATORS[fmt](header, rows, now or datetime.now())
