"""Pure-logic tests: run without a site.

	python -m unittest gulf_hr_compliance.tests.test_engines      (from apps/gulf_hr_compliance)
	bench --site <site> run-tests --app gulf_hr_compliance
"""

import unittest
from datetime import date, datetime

from gulf_hr_compliance.compliance import wps
from gulf_hr_compliance.compliance.documents import document_status, reminder_due
from gulf_hr_compliance.compliance.gratuity import calculate_gratuity
from gulf_hr_compliance.compliance.social_insurance import clamp, compute_contributions, contributory_wage
from gulf_hr_compliance.compliance.utils import category_matches, classify_nationality, parse_day_list
from gulf_hr_compliance.setup.country_rules import COUNTRY_RULES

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


class TestSocialInsurance(unittest.TestCase):
	def test_ksa_saudi(self):
		rules = RULES["Saudi Arabia"]["social_insurance_rules"]
		out = compute_contributions(10000, rules, "Nationals", "2026-11-30")
		self.assertAlmostEqual(sum(c["employee_amount"] for c in out), 975)
		self.assertAlmostEqual(sum(c["employer_amount"] for c in out), 1175)

	def test_ksa_expat_only_hazards(self):
		out = compute_contributions(10000, RULES["Saudi Arabia"]["social_insurance_rules"], "Expatriates")
		self.assertEqual([(c["employee_amount"], c["employer_amount"]) for c in out], [(0, 200)])

	def test_unknown_category_only_all_employees(self):
		out = compute_contributions(1000, RULES["Bahrain"]["social_insurance_rules"], None)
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
		self.assertEqual(lines[1], "SCR,1234567890123,803320101,2026-11-30,1405,112026,1,9800.00,AED,NOV26")
		self.assertEqual(wps.validate("UAE SIF", HEADER, ROWS), [])

	def test_uae_validation(self):
		errors = wps.validate("UAE SIF", dict(HEADER, employer_id="123"), [dict(ROWS[0], iban="")])
		self.assertEqual(len(errors), 2)

	def test_qatar_sif(self):
		name, content = wps.generate("Qatar SIF", HEADER, ROWS, NOW)
		self.assertEqual(name, "SIF_1234567890123_QNB_20261130_1405.csv")
		lines = content.strip().split("\r\n")
		self.assertEqual(len(lines), 4)
		self.assertTrue(lines[1].endswith("202611,9800.00,1,1"))
		self.assertTrue(lines[3].startswith("000001,28435612345,V123,Ali Hassan,QNB"))
		self.assertIn(",M,30,9800.00,6000.00,0,4000.00,200.00,Normal Payment,", lines[3])

	def test_other_formats(self):
		for fmt in ("Oman WPS CSV", "Saudi Mudad CSV", "Generic Bank CSV"):
			name, content = wps.generate(fmt, HEADER, ROWS, NOW)
			self.assertIn("9800.00", content, fmt)
			self.assertTrue(name.endswith(".csv"))


if __name__ == "__main__":
	unittest.main()
