"""Pure-logic tests: run without a site.

	python -m unittest gcc_hr_compliance.tests.test_engines      (from apps/gcc_hr_compliance)
	bench --site <site> run-tests --app gcc_hr_compliance
"""

import unittest
from datetime import date, datetime

from gcc_hr_compliance.compliance import wps
from gcc_hr_compliance.compliance.discipline import check_action
from gcc_hr_compliance.compliance.holidays import is_estimated
from gcc_hr_compliance.compliance.leave import allocate_tiers
from gcc_hr_compliance.compliance.working_hours import daily_cap, longest_run, weekly_summary
from gcc_hr_compliance.compliance.benefits import _shift_end, air_ticket_accrual, leave_provision, unearned_allocation
from gcc_hr_compliance.compliance.documents import document_status, gregorian_to_hijri, hijri_to_gregorian, reminder_due
from gcc_hr_compliance.compliance.gratuity import calculate_gratuity
from gcc_hr_compliance.compliance.si_filing import DEFAULT_COLUMNS, build_rows, columns_from_headers, guess_source, write_file
from gcc_hr_compliance.setup.country_rules import DEWS_RULES
from gcc_hr_compliance.compliance.social_insurance import clamp, compute_contributions, contributory_wage
from gcc_hr_compliance.compliance.utils import arabic_amount_in_words, category_matches, classify_nationality, parse_day_list
from gcc_hr_compliance.setup.country_rules import COUNTRY_RULES

RULES = {r["country"]: r for r in COUNTRY_RULES}


def rule(country):
	r = RULES[country]
	return {
		"year_days": r["year_days"],
		"month_days_divisor": r["month_days_divisor"],
		"min_service_years": r["min_service_years"],
		"cap_months": r["cap_months"],
		"slabs": r["gratuity_slabs"],
		"resignation_factors": r["resignation_factors"],
	}


def years(n):
	return n * 365


class TestGratuity(unittest.TestCase):
	def test_uae_under_five_years(self):
		# 3 years, basic 10,000: 3 * 21 * (10000/30) = 21,000
		res = calculate_gratuity(years(3), 10000, rule("United Arab Emirates"), "Termination by Employer")
		self.assertAlmostEqual(res.amount, 21000, places=2)

	def test_uae_over_five_years(self):
		# 7 years: 5*21 + 2*30 = 165 days * 333.33 = 55,000
		res = calculate_gratuity(years(7), 10000, rule("United Arab Emirates"), "Termination by Employer")
		self.assertAlmostEqual(res.amount, 55000, places=0)
		self.assertEqual(len(res.details), 2)

	def test_uae_cap_two_years_wage(self):
		res = calculate_gratuity(years(30), 10000, rule("United Arab Emirates"), "Termination by Employer")
		self.assertEqual(res.amount, 240000)

	def test_uae_below_one_year(self):
		res = calculate_gratuity(300, 10000, rule("United Arab Emirates"), "Termination by Employer")
		self.assertEqual(res.amount, 0)

	def test_uae_resignation_not_reduced(self):
		res = calculate_gratuity(years(3), 10000, rule("United Arab Emirates"), "Resignation")
		self.assertAlmostEqual(res.amount, 21000, places=2)

	def test_ksa_termination(self):
		# 6 years, wage 12,000: 5*0.5*12000 + 1*12000 = 42,000
		res = calculate_gratuity(years(6), 12000, rule("Saudi Arabia"), "Termination by Employer")
		self.assertAlmostEqual(res.amount, 42000, places=2)

	def test_ksa_resignation_factors(self):
		r = rule("Saudi Arabia")
		self.assertEqual(calculate_gratuity(years(1.5), 12000, r, "Resignation").amount, 0)
		# 3 yrs: 18,000 * 1/3
		self.assertAlmostEqual(calculate_gratuity(years(3), 12000, r, "Resignation").amount, 18000 * 0.3333, places=0)
		# 6 yrs: 42,000 * 2/3
		self.assertAlmostEqual(calculate_gratuity(years(6), 12000, r, "Resignation").amount, 42000 * 0.6667, places=0)
		self.assertAlmostEqual(calculate_gratuity(years(12), 12000, r, "Resignation").amount, 12000 * (2.5 + 7), places=0)

	def test_ksa_statutory_exception_full(self):
		res = calculate_gratuity(years(3), 12000, rule("Saudi Arabia"), "Resignation - Statutory Exception (Full Entitlement)")
		self.assertAlmostEqual(res.amount, 18000, places=2)

	def test_forfeiture(self):
		res = calculate_gratuity(years(6), 12000, rule("Saudi Arabia"), "Dismissal - Gratuity Forfeited")
		self.assertEqual(res.amount, 0)

	def test_qatar_three_weeks(self):
		res = calculate_gratuity(years(4), 9000, rule("Qatar"), "Termination by Employer")
		self.assertAlmostEqual(res.amount, 4 * 21 * 300, places=2)

	def test_kuwait_divisor_and_cap(self):
		r = rule("Kuwait")
		res = calculate_gratuity(years(4), 2600, r, "Termination by Employer")
		self.assertAlmostEqual(res.amount, 4 * 15 * 100, places=2)
		res = calculate_gratuity(years(40), 2600, r, "Termination by Employer")
		self.assertEqual(res.amount, 18 * 2600)
		self.assertEqual(calculate_gratuity(years(4), 2600, r, "Resignation").amount, 3000)

	def test_bahrain_and_oman(self):
		self.assertAlmostEqual(
			calculate_gratuity(years(5), 900, rule("Bahrain"), "End of Fixed-Term Contract").amount,
			3 * 450 + 2 * 900,
			places=2,
		)
		self.assertAlmostEqual(calculate_gratuity(years(2), 600, rule("Oman"), "Retirement").amount, 1200, places=2)

	def test_pro_rata_fraction(self):
		res = calculate_gratuity(365 * 2.5, 3000, rule("United Arab Emirates"), "Termination by Employer")
		self.assertAlmostEqual(res.amount, 2.5 * 21 * 100, places=2)


def si_total(country, base, category, on="2026-11-30", insured=None, service=None):
	r = RULES[country]
	out = compute_contributions(
		base, r["social_insurance_rules"], category, on, insured_on=insured, service_years=service,
		min_base=r["si_min_base"], max_base=r["si_max_base"],
	)
	return round(sum(c["employee_amount"] for c in out), 3), round(sum(c["employer_amount"] for c in out), 3)


class TestSocialInsurance(unittest.TestCase):
	def test_ksa_legacy_saudi(self):
		self.assertEqual(si_total("Saudi Arabia", 10000, "Nationals", insured="2020-01-01"), (975, 1175))

	def test_ksa_new_entrant_steps(self):
		# insured after 3 Jul 2024: annuities 10% each from 3 Jul 2026
		self.assertEqual(si_total("Saudi Arabia", 10000, "Nationals", insured="2025-01-01"), (1075, 1275))
		self.assertEqual(si_total("Saudi Arabia", 10000, "Nationals", "2026-01-31", "2025-01-01"), (1025, 1225))
		self.assertEqual(si_total("Saudi Arabia", 10000, "Nationals", "2028-08-31", "2025-01-01"), (1175, 1375))

	def test_ksa_expat_hazards_floor(self):
		self.assertEqual(si_total("Saudi Arabia", 10000, "Expatriates", insured="2020-01-01"), (0, 200))
		self.assertEqual(si_total("Saudi Arabia", 300, "Expatriates", insured="2020-01-01"), (0, 8))

	def test_law_version_needs_insured_date(self):
		# without an insured date neither annuities version applies (no double counting)
		self.assertEqual(si_total("Saudi Arabia", 10000, "Nationals"), (75, 275))

	def test_uae_gpssa_versions(self):
		self.assertEqual(si_total("United Arab Emirates", 15000, "Nationals", insured="2020-01-01"), (750, 1875))
		self.assertEqual(si_total("United Arab Emirates", 15000, "Nationals", insured="2024-01-01"), (1650, 1875))
		self.assertEqual(si_total("United Arab Emirates", 25000, "Nationals", insured="2024-01-01"), (2750, 3750))
		self.assertEqual(si_total("United Arab Emirates", 2000, "Nationals", insured="2024-01-01"), (330, 375))
		self.assertEqual(si_total("United Arab Emirates", 15000, "Expatriates", insured="2024-01-01"), (0, 0))

	def test_qatar_cap(self):
		self.assertEqual(si_total("Qatar", 150000, "Nationals"), (7000, 14000))

	def test_kuwait_bands(self):
		# 8% to 2,750 + 2.5% to 1,500; employer 11.5% to 2,750
		self.assertEqual(si_total("Kuwait", 2000, "Nationals"), (197.5, 230))
		self.assertEqual(si_total("Kuwait", 5000, "Nationals"), (257.5, 316.25))
		self.assertEqual(si_total("Kuwait", 100, "Nationals"), (24.15, 26.45))  # KWD 230 floor

	def test_bahrain(self):
		self.assertEqual(si_total("Bahrain", 1000, "Nationals", service=5), (80, 180))
		self.assertEqual(si_total("Bahrain", 1000, "Nationals", "2027-03-31", service=5), (80, 190))
		self.assertEqual(si_total("Bahrain", 1000, "Expatriates", service=2), (10, 72))
		self.assertEqual(si_total("Bahrain", 1000, "Expatriates", service=4), (10, 114))

	def test_oman(self):
		self.assertEqual(si_total("Oman", 1000, "Nationals"), (80, 145))
		self.assertEqual(si_total("Oman", 1000, "Expatriates"), (0, 20))
		self.assertEqual(si_total("Oman", 1000, "Expatriates", "2026-06-30"), (0, 10))
		self.assertEqual(si_total("Oman", 1000, "Expatriates", "2028-08-31"), (0, 30))

	def test_unknown_category_only_all_employees(self):
		out = compute_contributions(1000, RULES["Bahrain"]["social_insurance_rules"], None, "2026-11-30")
		self.assertEqual({c["contribution"] for c in out}, {"SIO Unemployment", "SIO Employment Injury"})

	def test_effective_dates(self):
		rules = [{"contribution_name": "X", "applies_to": "All Employees", "employee_rate": 5, "from_date": "2027-01-01"}]
		self.assertEqual(compute_contributions(100, rules, "Nationals", "2026-12-31"), [])
		self.assertEqual(len(compute_contributions(100, rules, "Nationals", "2027-01-31")), 1)

	def test_base_and_clamp(self):
		earnings = [
			{"salary_component": "Basic", "amount": 5000, "default_amount": 10000},
			{"salary_component": "Housing", "amount": 1250, "default_amount": 2500},
			{"salary_component": "Bonus", "amount": 999, "default_amount": 999},
			{"salary_component": "Basic", "amount": 50, "default_amount": 50, "additional_salary": "AS-1"},
		]
		self.assertEqual(contributory_wage(earnings, {"Basic", "Housing"}, True), 12500)
		self.assertEqual(contributory_wage(earnings, {"Basic", "Housing"}, False), 6250)
		# per-component limit: housing counted up to 2,000 (e.g. GRSIA housing QAR 6,000)
		self.assertEqual(contributory_wage(earnings, {"Basic": 0, "Housing": 2000}, True), 12000)
		self.assertEqual(contributory_wage(earnings, {"Basic": 0, "Housing": 2000}, False), 6250)
		self.assertEqual(clamp(50000, 1500, 45000), 45000)
		self.assertEqual(clamp(1000, 1500, 45000), 1500)
		self.assertEqual(clamp(0, 1500, 45000), 0)


class TestUtils(unittest.TestCase):
	def test_classification(self):
		self.assertEqual(classify_nationality("Saudi Arabia", "Saudi Arabia"), "Nationals")
		self.assertEqual(classify_nationality("Kuwait", "Saudi Arabia"), "GCC Nationals")
		self.assertEqual(classify_nationality("India", "Qatar"), "Expatriates")
		self.assertIsNone(classify_nationality(None, "Qatar"))

	def test_category_matches(self):
		self.assertTrue(category_matches("Non-Nationals", "GCC Nationals"))
		self.assertFalse(category_matches("Non-Nationals", "Nationals"))
		self.assertTrue(category_matches("All Employees", None))
		self.assertFalse(category_matches("Expatriates", None))

	def test_parse_days(self):
		self.assertEqual(parse_day_list("60, 30,7,x,0"), [60, 30, 7, 0])

	def test_document_status(self):
		today = date(2026, 11, 30)
		self.assertEqual(document_status(date(2026, 11, 29), today, True, 60), ("Expired", -1))
		self.assertEqual(document_status(date(2026, 12, 30), today, True, 60), ("Expiring Soon", 30))
		self.assertEqual(document_status(date(2027, 6, 1), today, True, 60)[0], "Valid")
		self.assertEqual(document_status(None, today, True, 60), ("No Expiry", None))
		self.assertEqual(document_status(date(2020, 1, 1), today, False, 60), ("Inactive", None))
		self.assertTrue(reminder_due(30, [60, 30, 7]))
		self.assertFalse(reminder_due(29, [60, 30, 7]))


ROWS = [
	{
		"employee": "HR-EMP-0001",
		"employee_name": "Ali Hassan",
		"person_id": "10012345678901",
		"residence_id": "28435612345",
		"visa_id": "V123",
		"bank_routing_code": "803320101",
		"bank_short_name": "QNB",
		"iban": "AE070331234567890123456",
		"start_date": "2026-11-01",
		"end_date": "2026-11-30",
		"days_in_period": 30,
		"payment_days": 30,
		"leave_days": 0,
		"basic_salary": 6000,
		"housing_allowance": 2500,
		"other_fixed": 500,
		"variable_income": 1000,
		"deductions": 200,
		"social_security_deduction": 0,
		"fixed_income": 8800,
		"net_pay": 9800,
		"overtime_pay": 600,
		"deduction_reason_code": "04",
		"notes": "Deductions: Salary Advance Deduction",
	}
]
HEADER = {
	"employer_id": "1234567890123",
	"employer_bank_routing_code": "803320101",
	"employer_bank_short_name": "QNB",
	"employer_iban": "QA58DOHB00001234567890ABCDEFG",
	"payer_id": "28435600000",
	"employer_reference": "NOV26",
	"from_date": "2026-11-01",
	"to_date": "2026-11-30",
	"currency": "AED",
}
NOW = datetime(2026, 11, 30, 14, 5, 9)


class TestWPS(unittest.TestCase):
	def test_uae_sif(self):
		name, content = wps.generate("UAE SIF", HEADER, ROWS, NOW)
		self.assertEqual(name, "1234567890123261130140509.SIF")
		lines = content.strip().split("\r\n")
		self.assertEqual(
			lines[0], "EDR,10012345678901,803320101,AE070331234567890123456,2026-11-01,2026-11-30,30,8800.00,1000.00,0"
		)
		# EVP follows its EDR; housing, conveyance, medical, passage, overtime, other, leave encashment
		self.assertEqual(lines[1], "EVP,10012345678901,803320101,0.00,0.00,0.00,0.00,600.00,400.00,0.00")
		self.assertEqual(lines[2], "SCR,1234567890123,803320101,2026-11-30,1405,112026,1,9800.00,AED,NOV26")
		self.assertEqual(wps.validate("UAE SIF", HEADER, ROWS), [])

	def test_uae_validation(self):
		errors = wps.validate("UAE SIF", dict(HEADER, employer_id="123"), [dict(ROWS[0], iban="")])
		self.assertEqual(len(errors), 2)

	def test_uae_bank_rules(self):
		spaced = dict(ROWS[0], iban="ae07 0331 2345 6789 0123 456")
		self.assertIn(",AE070331234567890123456,", wps.generate("UAE SIF", HEADER, [spaced], NOW)[1])
		self.assertEqual(wps.validate("UAE SIF", HEADER, [spaced]), [])
		bad = wps.validate("UAE SIF", dict(HEADER, employer_reference="a" * 36), [dict(ROWS[0], iban="AE070331234567890123457", leave_days=31)])
		self.assertEqual(len(bad), 3)
		self.assertEqual(wps.validate("UAE SIF", HEADER, [dict(ROWS[0], iban="CARD12345")]), [])

	def test_uae_evp_allowance_columns(self):
		row = dict(ROWS[0], evp_housing=300, evp_medical=150, overtime_pay=200)
		evp = wps.generate("UAE SIF", HEADER, [row], NOW)[1].split("\r\n")[1]
		# housing, conveyance, medical, passage, overtime, other, leave: adds up to the 1000.00 variable pay
		self.assertEqual(evp, "EVP,10012345678901,803320101,300.00,0.00,150.00,0.00,200.00,350.00,0.00")

	def test_adcb_procash(self):
		header = dict(HEADER, employer_bank_routing_code="600310101", employer_iban="AE070331234567890123456")
		card = dict(ROWS[0], iban="1234567")
		lines = wps.generate("ADCB PROCash SIF", header, [card], NOW)[1].split("\r\n")
		self.assertIn(",00000000000000001234567,", lines[0])  # salary card padded to 23 digits
		self.assertTrue(lines[2].endswith(",AED,AE070331234567890123456"))
		self.assertEqual(wps.validate("ADCB PROCash SIF", header, [card]), [])
		bad = wps.validate("ADCB PROCash SIF", dict(header, employer_bank_routing_code="803320101", currency="USD"), [dict(card, days_in_period=29)])
		self.assertEqual(len(bad), 3)

	def test_amounts_round_half_up(self):
		self.assertEqual((wps._amt(2.675), wps._amt3(0.0005), wps._amt(None)), ("2.68", "0.001", "0.00"))

	def test_qatar_sif(self):
		name, content = wps.generate("Qatar SIF", HEADER, ROWS, NOW)
		self.assertEqual(name, "SIF_1234567890123_QNB_20261130_1405.csv")
		lines = content.strip().split("\r\n")
		self.assertEqual(len(lines), 4)
		# Payer EID blank because Payer QID is given (mutually exclusive)
		self.assertTrue(lines[1].startswith("1234567890123,20261130,1405,,28435600000,QNB,"))
		self.assertTrue(lines[1].endswith("202611,9800.00,1,1"))
		self.assertEqual(len(lines[2].split(",")), 22)
		rec = lines[3].split(",")
		self.assertEqual(rec[:4], ["000001", "28435612345", "", "Ali Hassan"])  # QID given, so no Visa ID
		self.assertEqual(rec[6:14], ["M", "30", "9800.00", "6000.00", "0", "4000.00", "200.00", "Normal Payment"])
		self.assertEqual(rec[15:20], ["2500.00", "0.00", "0.00", "600.00", "4"])

	def test_other_formats(self):
		for fmt in ("Oman WPS CSV", "Saudi Mudad CSV", "Generic Bank CSV"):
			name, content = wps.generate(fmt, HEADER, ROWS, NOW)
			self.assertTrue("9800.00" in content or "9800.000" in content, fmt)
			self.assertTrue(name.endswith(".csv"))


	def test_bahrain_lmra_excel(self):
		import io

		from openpyxl import load_workbook

		row = dict(ROWS[0], social_allowance=50, net_pay=980.125, variable_income=100)
		name, content = wps.generate("Bahrain LMRA Excel", dict(HEADER, currency="BHD"), [row], NOW)
		self.assertEqual(name, "WPS_Salary_File_1234567890123_202611.xlsx")
		ws = load_workbook(io.BytesIO(content))["WPS - Salary File"]
		rows = list(ws.iter_rows(values_only=True))
		self.assertEqual(list(rows[0]), wps.LMRA_COLUMNS)
		self.assertEqual(
			list(rows[1]),
			["28435612345", "Ali Hassan", "AE070331234567890123456", "BHD", 830.125, 50, 100, 980.125, 11, 2026],
		)
		self.assertEqual(wps.validate("Bahrain LMRA Excel", HEADER, [row]), [])
		self.assertEqual(len(wps.validate("Bahrain LMRA Excel", HEADER, [row] * 1001)), 1)


	def test_uae_without_evp(self):
		_name, content = wps.generate("UAE SIF", dict(HEADER, include_evp=0), ROWS, NOW)
		self.assertNotIn("EVP", content)

	def test_kuwait_bank_excel(self):
		import io

		from openpyxl import load_workbook

		kw = dict(ROWS[0], iban="KW81CBKU0000000000001234560101")
		nbk = dict(ROWS[0], iban="KW36NBOK0000000000000007000006", net_pay=568.5)
		header = dict(HEADER, company_name="GCC Demo Kuwait WLL", employer_iban="KW02ABKK0000000000001299123456")
		name, content = wps.generate("Kuwait Bank Salary Excel", header, [kw, nbk], NOW)
		self.assertEqual(name, "SALARY_1234567890123_202611.xlsx")
		rows = list(load_workbook(io.BytesIO(content))["Employee_Salary_Details"].iter_rows(values_only=True))
		self.assertEqual(rows[0][:2], ("Company Name", "GCC Demo Kuwait WLL"))
		self.assertEqual(rows[2][:2], ("Record Count", 2))
		self.assertEqual(rows[3][:2], ("Total Amount", 10368.5))
		self.assertEqual(rows[5], ("IBAN Number", "Employee Name", "Civil ID", "Type", "Amount", "Bank Code"))
		self.assertEqual(rows[6], ("KW81CBKU0000000000001234560101", "ALI HASSAN", "28435612345", "SAL", 9800, None))
		self.assertEqual(rows[7][-1], 1)  # NBK

	def test_oman_wps(self):
		name, content = wps.generate("Oman WPS CSV", dict(HEADER, payer_id=""), ROWS, NOW)
		self.assertEqual(name, "SIF_1234567890123_QNB_20261130_001.csv")
		lines = content.strip().split("\r\n")
		self.assertTrue(lines[1].endswith(",2026,11,9800.000,1,Salary"))
		rec = lines[3].split(",")
		self.assertEqual(rec[0:3], ["C", "28435612345", "HR-EMP-0001"])
		# Net = Basic + Extra - Deductions - Social security
		self.assertEqual(rec[8:14], ["9800.000", "6000.000", "0", "4000.000", "200.000", "0.000"])
		zero = dict(ROWS[0], net_pay=0, notes="")
		self.assertEqual(len(wps.validate("Oman WPS CSV", HEADER, [zero])), 1)


from gcc_hr_compliance.compliance.payroll_checks import deduction_breach, minimum_wage_breaches  # noqa: E402
from gcc_hr_compliance.compliance.separation import separation_terms  # noqa: E402
from gcc_hr_compliance.compliance.utils import active_target, nationalisation_weight  # noqa: E402
from gcc_hr_compliance.compliance.wps_tracking import wps_due_date, wps_status  # noqa: E402
from gcc_hr_compliance.gcc_hr_compliance.report.government_fees_forecast.government_fees_forecast import fee_cost  # noqa: E402
from gcc_hr_compliance.gcc_hr_compliance.report.omani_increment_planner.omani_increment_planner import (  # noqa: E402
	increment_for_score,
)


class TestSection3(unittest.TestCase):
	def test_minimum_wage(self):
		uae = RULES["United Arab Emirates"]["minimum_wage_rules"]
		self.assertEqual(len(minimum_wage_breaches(5000, 3000, uae, "Nationals", "2026-11-30")), 1)
		self.assertEqual(minimum_wage_breaches(5000, 3000, uae, "Expatriates", "2026-11-30"), [])
		self.assertEqual(minimum_wage_breaches(5000, 3000, uae, "Nationals", "2025-12-31"), [])
		oman = RULES["Oman"]["minimum_wage_rules"]
		self.assertEqual(len(minimum_wage_breaches(330, 200, oman, "Nationals", "2026-11-30")), 1)  # basic < 225
		self.assertEqual(deduction_breach(1000, 600, 50)[:16], "Deductions are 6")
		self.assertIsNone(deduction_breach(1000, 400, 50))

	def test_wps_deadline(self):
		self.assertEqual(wps_due_date(date(2026, 11, 30), 1), date(2026, 12, 1))
		self.assertIsNone(wps_due_date(date(2026, 11, 30), 0))
		due = date(2026, 12, 1)
		self.assertEqual(wps_status(due, True, None, date(2026, 11, 30)), "Generated")
		self.assertEqual(wps_status(due, False, None, date(2026, 12, 2)), "Overdue")
		self.assertEqual(wps_status(due, True, date(2026, 12, 1), date(2026, 12, 5)), "Submitted")
		self.assertEqual(wps_status(due, True, date(2026, 12, 3), date(2026, 12, 5)), "Submitted Late")

	def test_separation(self):
		ksa, qa, om = RULES["Saudi Arabia"], RULES["Qatar"], RULES["Oman"]
		self.assertEqual(separation_terms(ksa, "Termination by Employer", 3)["notice_days"], 60)
		t = separation_terms(ksa, "Resignation", 3)
		self.assertEqual((t["notice_days"], t["settlement_days"]), (30, 14))
		self.assertEqual(separation_terms(qa, "Resignation", 1)["notice_days"], 30)
		self.assertEqual(separation_terms(qa, "Resignation", 3)["notice_days"], 60)
		self.assertEqual(separation_terms(qa, "Resignation without Required Notice", 3)["gratuity_reason"],
						 "Dismissal - Gratuity Forfeited")
		self.assertEqual(separation_terms(ksa, "Resignation without Required Notice", 3)["gratuity_reason"], "Resignation")
		self.assertEqual(separation_terms(om, "Termination by Employer", 3, "Daily")["notice_days"], 15)

	def test_nationalisation(self):
		w = RULES["Saudi Arabia"]["nationalisation_weights"]
		self.assertEqual(nationalisation_weight(4500, w, "2026-11-30"), 1)
		self.assertEqual(nationalisation_weight(3500, w, "2026-11-30"), 0.5)
		self.assertEqual(nationalisation_weight(2500, w, "2026-11-30"), 0)
		self.assertEqual(nationalisation_weight(4500, w, "2027-06-01"), 0.5)  # threshold rises to 5,000
		self.assertEqual(nationalisation_weight(4500, w, "2026-11-30", part_time=True, part_time_weight=0.5), 0.5)
		self.assertEqual(nationalisation_weight(9000, w, "2026-11-30", registered=False, require_registered=True), 0)
		uae = RULES["United Arab Emirates"]["nationalisation_weights"]
		self.assertEqual(nationalisation_weight(5000, uae, "2026-06-30"), 1)
		self.assertEqual(nationalisation_weight(5000, uae, "2026-07-01"), 0)
		t = RULES["United Arab Emirates"]["nationalisation_targets"]
		self.assertEqual(active_target(t, "2026-05-01")["target_percent"], 9)
		self.assertEqual(active_target(t, "2026-07-01")["target_percent"], 10)
		self.assertEqual(active_target(t, "2027-03-01")["target_percent"], 10)

	def test_fees_and_increments(self):
		fees = RULES["Bahrain"]["government_fees"]
		counts = {"Expatriates": 4, "Nationals": 3}
		monthly = {f["fee_name"]: fee_cost(f, counts, "2026-11-30")[1] for f in fees if fee_cost(f, counts, "2026-11-30")[0]}
		self.assertEqual(monthly, {"LMRA Work Permit Fee": 35, "LMRA Healthcare Fee": 30, "LMRA Monthly Fee (1-5 expatriates)": 30})
		self.assertEqual(fee_cost(fees[3], {"Expatriates": 7}, "2026-11-30"), (7, 87.5))
		rules = RULES["Oman"]["increment_rules"]
		self.assertEqual(increment_for_score(4.6, rules)["increment_percent"], 5)
		self.assertEqual(increment_for_score(3.0, rules)["increment_percent"], 3)
		self.assertIsNone(increment_for_score(None, rules))

	def test_oman_savings_scheme_on_basic(self):
		out = compute_contributions(1500, RULES["Oman"]["social_insurance_rules"], "Expatriates", "2027-08-31",
									max_base=3000, basic_wage=1000)
		saving = [c for c in out if c["contribution"] == "SPF Expatriate Savings Scheme"][0]
		self.assertEqual(saving["employer_amount"], 90)


from gcc_hr_compliance.compliance.overtime import limit_breaches, overtime_amount, spread  # noqa: E402


class TestOvertime(unittest.TestCase):
	def test_pricing_by_country(self):
		uae = RULES["United Arab Emirates"]
		# basic 6,000: hourly 6000/30/8 = 25; normal 1.25 -> 31.25 x 4 h = 125
		self.assertEqual(overtime_amount(4, "Normal", 6000, 10000, uae)[0], 125)
		self.assertEqual(overtime_amount(2, "Night", 6000, 10000, uae)[0], 75)  # 1.5
		ksa = RULES["Saudi Arabia"]
		# KSA: hourly gross 10000/240 + 0.5 x hourly basic 6000/240 = 41.667 + 12.5
		self.assertAlmostEqual(overtime_amount(1, "Normal", 6000, 10000, ksa)[0], 54.167, places=3)
		kw = RULES["Kuwait"]
		self.assertAlmostEqual(overtime_amount(1, "Public Holiday", 600, 1200, kw)[0], 10, places=3)  # gross x 2
		om = RULES["Oman"]
		self.assertAlmostEqual(overtime_amount(1, "Rest Day", 480, 800, om)[0], 4, places=3)  # basic x 2

	def test_limits(self):
		uae, kw, om = RULES["United Arab Emirates"], RULES["Kuwait"], RULES["Oman"]
		self.assertEqual(limit_breaches([2, 2, 1.5], 40, uae), [])
		self.assertEqual(len(limit_breaches([3, 2], 40, uae)), 1)  # 3 h > 2 h/day
		self.assertEqual(len(limit_breaches([2], 181, kw)), 1)  # Kuwait 180 h a year
		self.assertEqual(limit_breaches([4], 100, om), [])  # Oman 8 + 4 = 12
		self.assertEqual(len(limit_breaches([4.5], 100, om)), 2)  # over 4 h/day and over 12 h total
		self.assertEqual(spread(9, 3), [3, 3, 3])
		self.assertEqual(spread(5, 0), [5])


class TestBenefits(unittest.TestCase):
	def test_air_ticket_accrual(self):
		r = air_ticket_accrual(date(2026, 1, 1), date(2026, 7, 2), 12, 2400)  # 182 days of a 12-month cycle
		self.assertAlmostEqual(r["accrued"], 2400 * 182 * 12 / 365 / 12, places=2)
		self.assertEqual(r["next_due"], date(2027, 1, 1))
		self.assertEqual(air_ticket_accrual(date(2025, 8, 31), date(2026, 1, 1), 6, 1000)["next_due"], date(2026, 2, 28))
		self.assertEqual(air_ticket_accrual(date(2026, 1, 1), date(2025, 12, 1), 12, 1000)["accrued"], 0)
		self.assertEqual(air_ticket_accrual(date(2026, 1, 1), date(2026, 6, 1), 0, 1000)["accrued"], 0)
		# unpaid leave does not earn ticket value
		with_lwp = air_ticket_accrual(date(2026, 1, 1), date(2026, 7, 2), 12, 2400, unpaid_days=30)["accrued"]
		self.assertAlmostEqual(with_lwp, 2400 * 152 * 12 / 365 / 12, places=2)
		# unused tickets keep accruing past the due date
		self.assertGreater(air_ticket_accrual(date(2024, 1, 1), date(2026, 1, 1), 12, 1000)["accrued"], 1990)

	def test_leave_provision(self):
		self.assertEqual(leave_provision(10, 9000, 30), 3000)
		self.assertEqual(leave_provision(-2, 9000, 30), 0)  # overdrawn leave is not an asset
		self.assertEqual(leave_provision(5, 3000, 0), 500)  # no divisor -> 30

	def test_unearned_allocation(self):
		y0, y1 = date(2026, 1, 1), date(2026, 12, 31)
		self.assertAlmostEqual(unearned_allocation(30, y0, y1, date(2026, 6, 30)), 30 * 184 / 365)  # half a year earned
		self.assertEqual(unearned_allocation(30, y0, y1, y1), 0)
		self.assertEqual(unearned_allocation(30, y0, y1, date(2027, 2, 1)), 0)
		self.assertAlmostEqual(unearned_allocation(30, y0, y1, date(2025, 12, 1)), 30)  # nothing earned before it starts

	def test_arabic_amount_in_words(self):
		self.assertEqual(arabic_amount_in_words(8662, "AED"), "فقط ثمانية آلاف و ستمائة و اثنان و ستون درهم إماراتي لا غير")
		self.assertIn("و 567/1000", arabic_amount_in_words(1234.567, "KWD"))
		self.assertIn("و 50/100", arabic_amount_in_words(10.5, "SAR"))

	def test_shift_end(self):
		self.assertEqual(_shift_end("09:00:00", 6), "15:00:00")
		self.assertEqual(_shift_end("20:30:00", 6), "02:30:00")


class TestSIFiling(unittest.TestCase):
	REC = {"Insurance No": "SI-1", "Employee Name": "A", "Contributory Wage": 375.0, "Employee Share": 30.0}

	def test_default_layout(self):
		header, rows = build_rows([self.REC])
		self.assertEqual(header, [c["column_header"] for c in DEFAULT_COLUMNS])
		self.assertEqual(rows[0][header.index("Insurance No")], "SI-1")

	def test_custom_layout(self):
		cols = [{"column_header": "رقم المشترك", "source": "Insurance No"},
				{"column_header": "Wage", "source": "Contributory Wage"},
				{"column_header": "Type", "source": "Fixed Value", "fixed_value": "M"}]
		header, rows = build_rows([self.REC], cols)
		self.assertEqual(header, ["رقم المشترك", "Wage", "Type"])
		self.assertEqual(rows, [["SI-1", 375.0, "M"]])
		self.assertEqual(write_file(header, rows, "CSV", 3).decode().splitlines()[1], "SI-1,375.000,M")
		self.assertEqual(write_file(header, rows, "Excel")[:2], b"PK")  # xlsx is a zip

	def test_template_headers(self):
		guesses = {h: guess_source(h) for h in (
			"Civil ID No", "Insured Name", "Social Security No.", "Basic Salary", "Employee Share", "Employer Share",
			"Total Contribution", "Month", "Record Type", "الرقم المدني", "الاسم", "الأجر الخاضع للاشتراك", "حصة صاحب العمل", "نوع السجل")}
		self.assertEqual(guesses, {
			"Civil ID No": "National / Residence ID", "Insured Name": "Employee Name", "Social Security No.": "Insurance No",
			"Basic Salary": "Contributory Wage", "Employee Share": "Employee Share", "Employer Share": "Employer Share",
			"Total Contribution": "Total", "Month": "Period (YYYY-MM)", "Record Type": "Fixed Value",
			"الرقم المدني": "National / Residence ID", "الاسم": "Employee Name", "الأجر الخاضع للاشتراك": "Contributory Wage",
			"حصة صاحب العمل": "Employer Share", "نوع السجل": "Fixed Value"})
		self.assertEqual(len(columns_from_headers(["A", None, " ", "Name"])), 2)  # blank headers skipped


class TestLifecycle(unittest.TestCase):
	def test_sick_tiers(self):
		ksa = [("Full", 30), ("75%", 60), ("Unpaid", None)]
		self.assertEqual(allocate_tiers(10, ksa), [("Full", 10)])
		self.assertEqual(allocate_tiers(45, [("Full", 20), ("75%", 60), ("Unpaid", None)]), [("Full", 20), ("75%", 25)])
		self.assertEqual(allocate_tiers(100, [("Full", 0), ("75%", 60), ("Unpaid", None)]), [("75%", 60), ("Unpaid", 40)])
		# no unpaid tier: the last tier takes the rest rather than cutting the leave short
		self.assertEqual(allocate_tiers(20, [("Full", 5), ("Half", 10)]), [("Full", 5), ("Half", 15)])

	def test_discipline(self):
		ksa = {"discipline_charge_days": 30, "discipline_penalty_days": 30, "discipline_max_fine_days": 5}
		d, problems = check_action(ksa, date(2026, 11, 1), date(2026, 11, 5), date(2026, 11, 10), date(2026, 11, 12), "Fine", 2, 0)
		self.assertEqual((d["charge_deadline"], d["penalty_deadline"], problems), (date(2026, 12, 1), date(2026, 12, 10), []))
		_d, late = check_action(ksa, date(2026, 11, 1), date(2026, 12, 5), date(2026, 12, 6), date(2027, 1, 20), "Written Warning")
		self.assertEqual(len(late), 2)  # charged after 30 days, penalty after 30 days
		_d, cap = check_action(ksa, date(2026, 11, 1), date(2026, 11, 2), date(2026, 11, 3), date(2026, 11, 4), "Fine", 3, 3)
		self.assertIn("limit is 5", cap[0])
		_d, no_inv = check_action(ksa, date(2026, 11, 1), None, None, date(2026, 11, 4), "Written Warning")
		self.assertEqual(len(no_inv), 1)
		self.assertEqual(check_action(ksa, date(2026, 11, 1), None, None, date(2026, 11, 4), "Written Notice")[1], [])
		self.assertEqual(check_action({}, date(2026, 1, 1), date(2027, 1, 1), date(2027, 1, 2), date(2027, 6, 1), "Fine", 9)[1], [])

	def test_working_hours(self):
		uae = {"max_weekly_hours": 48, "max_daily_hours": 8, "max_overtime_hours_per_day": 2, "ramadan_daily_hours": 6}
		self.assertEqual(daily_cap(uae), 10)
		self.assertEqual(daily_cap({"max_total_daily_hours": 12, "max_daily_hours": 8}), 12)
		week = [(date(2026, 11, 16) + __import__("datetime").timedelta(days=n), 11 if n % 2 == 0 else 9) for n in range(7)]
		row = weekly_summary(week, uae)[0]
		self.assertEqual((row["days_worked"], row["hours"], row["overtime_hours"], row["days_over_cap"]), (7, 71, 23, 4))
		self.assertEqual(longest_run([d for d, _h in week] + [date(2026, 11, 24)]), (7, date(2026, 11, 22)))
		ramadan = weekly_summary([(date(2027, 2, 15), 8)], uae, (date(2027, 2, 8), date(2027, 3, 9)))[0]
		self.assertEqual(ramadan["ramadan_days_over"], 1)

	def test_estimated_holidays(self):
		self.assertTrue(is_estimated("Eid al-Fitr (estimated)"))
		self.assertTrue(is_estimated("عيد الفطر (تقديري)"))
		self.assertFalse(is_estimated("National Day"))



class TestCustomBankLayout(unittest.TestCase):
	def test_layout_follows_columns_and_decimals(self):
		cols = columns_from_headers(["Staff IBAN", "Civil ID", "Amount (KWD)", "Note"], salary=True)
		self.assertEqual([c["source"] for c in cols], ["IBAN / Account", "National / Residence ID", "Net Pay", "Fixed Value"])
		header = {"to_date": "2026-11-30", "currency": "KWD", "layout_columns": cols}
		rows = [{"employee": "E1", "employee_name": "A", "iban": "KW81 CBKU 0000", "residence_id": "290", "net_pay": 512.3456}]
		name, content = wps.generate("Custom Bank Layout", header, rows)
		self.assertTrue(name.endswith("202611.csv"))
		self.assertEqual(content.splitlines(), ["Staff IBAN,Civil ID,Amount (KWD),Note", "KW81CBKU0000,290,512.346,"])
		self.assertEqual(wps.validate("Custom Bank Layout", {}, rows), ["Add the Bank File Columns on the GCC Country Rule first."])


class TestDEWS(unittest.TestCase):
	def employer(self, years, member=True, category="Expatriates"):
		got = compute_contributions(20000, DEWS_RULES, category, service_years=years, basic_wage=10000, dews_member=member)
		return [round(c["employer_amount"], 2) for c in got]

	def test_tiers_and_membership(self):
		self.assertEqual(self.employer(2), [583.0])
		self.assertEqual(self.employer(5), [833.0])
		self.assertEqual(self.employer(2, member=False), [])
		self.assertEqual(self.employer(2, category="Nationals"), [])


class TestHijri(unittest.TestCase):
	def test_known_dates_and_round_trip(self):
		self.assertEqual(hijri_to_gregorian(1445, 1, 1), date(2023, 7, 19))
		self.assertEqual(gregorian_to_hijri(date(2026, 2, 18)), (1447, 9, 1))
		for n in range(0, 30000, 37):
			day = date.fromordinal(730000 + n)
			self.assertEqual(hijri_to_gregorian(*gregorian_to_hijri(day)), day)
		with self.assertRaises(ValueError):
			hijri_to_gregorian(1447, 13, 1)


class TestArabicTranslations(unittest.TestCase):
	def test_placeholders_match(self):
		import csv, os, re
		path = os.path.join(os.path.dirname(__file__), "..", "translations", "ar.csv")
		with open(path, encoding="utf-8") as f:
			for source, target in csv.reader(f):
				self.assertTrue(target.strip(), source)
				self.assertEqual(set(re.findall(r"\{\d\}", source)), set(re.findall(r"\{\d\}", target)), source)

if __name__ == "__main__":
	unittest.main()
