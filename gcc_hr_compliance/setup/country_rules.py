"""Default GCC Country Rule records created on install.

These defaults were checked against law-firm / Big-4 / official summaries in
Nov 2026 (rates, gratuity, leave, WPS); items noted "unconfirmed" remain open. Laws and contribution rates change frequently (e.g. KSA
annuity rates for new entrants step up yearly, Oman's Social Protection Law is
being phased in), so every value lives in the editable GCC Country Rule record:
have your legal / payroll advisor confirm them before going live. Existing
records are never overwritten on migrate.
"""


def slabs(*rows):
	return [{"from_year": a, "to_year": b, "days_per_year": d} for a, b, d in rows]


def factors(*rows):
	return [{"from_year": a, "to_year": b, "fraction": f} for a, b, f in rows]


def si(name, applies_to, ee, er, notes="", **conditions):
	"""conditions: from_date, to_date, insured_from, insured_before, wage_from, wage_to,
	service_years_from, service_years_to, min_base, max_base (see GCC Social Insurance Rule)."""
	return {
		"contribution_name": name,
		"applies_to": applies_to,
		"employee_rate": ee,
		"employer_rate": er,
		"notes": notes,
		**conditions,
	}


# DIFC DEWS: employer-only monthly contribution on basic wage, only for employees ticked DIFC DEWS Member
DEWS_RULES = [
	si("DIFC DEWS (first 5 years)", "Expatriates", 0, 5.83,
	   "DIFC Employment Law: 5.83% of basic wage for the first 5 years of service. Confirm who is covered with DIFCA",
	   service_years_to=5, basic_wage_only=1, free_zone_only=1),
	si("DIFC DEWS (after 5 years)", "Expatriates", 0, 8.33,
	   "DIFC Employment Law: 8.33% of basic wage from the 5th year of service",
	   service_years_from=5, basic_wage_only=1, free_zone_only=1),
]


def minwage(applies_to, amount, basis="Gross", action="Warn", from_date=None, notes=""):
	return {"applies_to": applies_to, "min_amount": amount, "wage_basis": basis, "action": action,
			"from_date": from_date, "notes": notes}


def weight(wage_from, wage_to, w, from_date=None, to_date=None, notes=""):
	return {"wage_from": wage_from, "wage_to": wage_to, "weight": w, "from_date": from_date, "to_date": to_date,
			"notes": notes}


def fee(name, amount, frequency="Monthly", applies_to="Expatriates", from_date=None, to_date=None,
		headcount_from=0, headcount_to=0, notes=""):
	return {"fee_name": name, "amount": amount, "frequency": frequency, "applies_to": applies_to,
			"from_date": from_date, "to_date": to_date, "headcount_from": headcount_from,
			"headcount_to": headcount_to, "notes": notes}


def bahrain_fees():
	out = []
	years = [("2026", 105, 90, 7.5, 12.5), ("2027", 111, 108, 10, 15), ("2028", 118, 126, 20, 20), ("2029", 125, 144, 30, 30)]
	for i, (y, permit, health, small, large) in enumerate(years):
		till = None if i == len(years) - 1 else f"{y}-12-31"
		src = "Edict 79/2025"
		out += [
			fee("LMRA Work Permit Fee", permit, "Annual", from_date=f"{y}-01-01", to_date=till, notes=src),
			fee("LMRA Healthcare Fee", health, "Annual", from_date=f"{y}-01-01", to_date=till, notes=src),
			fee("LMRA Monthly Fee (1-5 expatriates)", small, from_date=f"{y}-01-01", to_date=till,
				headcount_from=1, headcount_to=5, notes=src),
			fee("LMRA Monthly Fee (6+ expatriates)", large, from_date=f"{y}-01-01", to_date=till,
				headcount_from=6, notes=src),
		]
	return out


def leave(name, days=0, lwp=0, ppl=0, fraction=0, max_cont=0, after=0, carry=0, notes="", max_carry=0):
	return {
		"leave_type_name": name,
		"annual_allocation": days,
		"is_lwp": lwp,
		"is_ppl": ppl,
		"fraction_of_daily_salary": fraction,
		"max_continuous_days": max_cont,
		"applicable_after": after,
		"is_carry_forward": carry,
		"max_carry_forward": max_carry,
		"notes": notes,
	}


COUNTRY_RULES = [
	{
		"country": "United Arab Emirates",
		"currency": "AED",
		"national_label": "Emirati",
		"labour_law_reference": "Federal Decree-Law No. 33 of 2021 (Labour Relations) and Cabinet Resolution No. 1 of 2022",
		"max_weekly_hours": 48,
		"max_daily_hours": 8,
		"ramadan_daily_hours": 6,
		"overtime_rate": 1.25,
		"overtime_wage_basis": "Basic",
		"max_overtime_hours_per_year": 0,
		"max_total_daily_hours": 0,
		"overtime_rate_night": 1.5,
		"overtime_rate_rest_day": 1.5,
		"overtime_rate_public_holiday": 1.5,
		"nationalization_program": "Emiratisation (Nafis)",
		"nationalization_target": 10,  # cumulative end-2026 (9% at 30 Jun 2026); +2% a year in two halves
		"nationalization_min_headcount": 50,
		"count_gcc_as_nationals": 0,
		"max_probation_days": 180,
		"probation_notice_days": 14,
		"notice_period_days": 30,
		"employee_notice_days": 30,
		"notice_period_days_senior": 0,
		"notice_seniority_years": 0,
		"contract_notes": "Notice 30-90 days (Art. 43). Probation: employer 14 days' notice; employee 1 month if joining a UAE employer, 14 days if leaving the UAE. Fixed-term contracts only.",
		"gratuity_applies_to": "Expatriates",
		"min_service_years": 1,
		"cap_months": 24,
		"month_days_divisor": 30,
		"year_days": 365,
		"exclude_unpaid_leave": 1,
		"gratuity_slabs": slabs((0, 5, 21), (5, 0, 30)),
		"resignation_factors": [],
		"gratuity_notes": "21 days' basic wage per year for the first 5 years, 30 days thereafter; total capped at 2 years' wage; "
		"no reduction on resignation under the 2021 law. Base = basic wage. UAE/GCC nationals are covered by pension instead.",
		"social_insurance_scheme": "GPSSA",
		"si_min_base": 3000,
		"si_max_base": 70000,
		"si_base_on_full_month": 1,
		"social_insurance_rules": [
			si("GPSSA Pension (old law)", "Nationals", 5, 12.5,
			   "Federal Law 7/1999: insured before 31 Oct 2023 (government adds 2.5%)",
			   insured_before="2023-10-31"),
			si("GPSSA Pension (Decree-Law 57/2023)", "Nationals", 11, 12.5,
			   "Insured from 31 Oct 2023, contribution salary below AED 20,000 (government adds 2.5%)",
			   insured_from="2023-10-31", wage_to=20000),
			si("GPSSA Pension (Decree-Law 57/2023, AED 20,000+)", "Nationals", 11, 15,
			   "Insured from 31 Oct 2023, contribution salary AED 20,000+: employer pays the government's 2.5% too",
			   insured_from="2023-10-31", wage_from=20000),
			*DEWS_RULES,
		],
		"annual_leave_days": 30,
		"annual_leave_days_senior": 30,
		"annual_leave_seniority_years": 0,
		"statutory_leaves": [
			leave("Annual Leave", 30, carry=1, notes="Art. 29: 30 days/yr after 1 yr; 2 days/month after 6 months"),
			leave("Sick Leave - Full Pay", 15, after=90, notes="Art. 31: first 15 days full pay (after probation)"),
			leave("Sick Leave - Half Pay", 30, ppl=1, fraction=0.5, after=90, notes="Next 30 days half pay"),
			leave("Sick Leave - Unpaid", 45, lwp=1, after=90, notes="Next 45 days unpaid"),
			leave("Maternity Leave - Full Pay", 0, notes="Art. 30: 45 days full pay"),
			leave("Maternity Leave - Half Pay", 0, ppl=1, fraction=0.5, notes="Next 15 days half pay"),
			leave("Parental Leave", 5, notes="5 working days within 6 months of birth"),
			leave("Bereavement Leave", 0, notes="5 days (spouse), 3 days (parent, child, sibling, grandparent)"),
			leave("Study Leave", 10, notes="10 days/yr, after 2 years' service, UAE-accredited institution"),
		],
		"wps_format": "UAE SIF",
		"wps_notes": "MOHRE WPS (Ministerial Resolution 340/2026, from 1 Jun 2026): wages due by the 1st, no grace period, at least 85% of wages through WPS. EDR fixed + variable must equal net paid.",
		"wps_due_days": 1,
		"wps_min_paid_percent": 85,
		"wps_alert_days_before": 2,
		"max_overtime_hours_per_day": 2,
		"night_start": "22:00:00",
		"night_end": "04:00:00",
		"minimum_wage_rules": [
			minwage("Nationals", 6000, from_date="2026-01-01",
					notes="Emirati minimum salary; existing staff to be raised by 30 Jun 2026"),
		],
		"nationalisation_wage_basis": "Gross Pay",
		"nationalisation_weights": [
			weight(0, 6000, 0, from_date="2026-07-01", notes="Emiratis paid below AED 6,000 do not count from 1 Jul 2026"),
		],
		"nationalisation_targets": [
			{"deadline": "2026-06-30", "target_percent": 9, "monthly_penalty": 10000, "notes": "50+ employees: +1% per half-year"},
			{"deadline": "2026-12-31", "target_percent": 10, "monthly_penalty": 10000, "notes": "AED 120,000 a year per missing Emirati"},
		],
		"final_settlement_days_employer": 14,
		"final_settlement_days_employee": 14,
	},
	{
		"country": "Saudi Arabia",
		"currency": "SAR",
		"national_label": "Saudi",
		"labour_law_reference": "Labour Law (Royal Decree M/51) as amended by Royal Decree M/44 (2024)",
		"max_weekly_hours": 48,
		"max_daily_hours": 8,
		"ramadan_daily_hours": 6,
		"overtime_rate": 1.5,
		"overtime_wage_basis": "Gross + Premium on Basic",
		"max_overtime_hours_per_year": 720,
		"max_total_daily_hours": 0,
		"overtime_notes": "Art. 107: hourly wage + 50% of hourly basic. Annual overtime commonly capped at 720 h by ministerial resolution (unconfirmed).",
		"max_overtime_hours_per_day": 0,
		"overtime_rate_night": 1.5,
		"overtime_rate_rest_day": 1.5,
		"overtime_rate_public_holiday": 1.5,
		"nationalization_program": "Saudization (Nitaqat)",
		"nationalization_target": 0,
		"nationalization_min_headcount": 1,
		"count_gcc_as_nationals": 0,
		"max_probation_days": 180,
		"probation_notice_days": 0,
		"notice_period_days": 60,
		"employee_notice_days": 30,
		"notice_period_days_senior": 0,
		"notice_seniority_years": 0,
		"contract_notes": 'Indefinite contracts: employer 60 days, employee 30 days. Resignation deemed accepted after 30 days (employer may defer up to 60). Probation max 180 days, not renewable.',
		"gratuity_applies_to": "All Employees",
		"min_service_years": 0,
		"cap_months": 0,
		"month_days_divisor": 30,
		"year_days": 365,
		"exclude_unpaid_leave": 1,
		"gratuity_slabs": slabs((0, 5, 15), (5, 0, 30)),
		"resignation_factors": factors((0, 2, 0), (2, 5, 0.3333), (5, 10, 0.6667), (10, 0, 1)),
		"gratuity_notes": "Art. 84: half month's wage per year for the first 5 years, one month thereafter. "
		"Art. 85: resignation earns 1/3 (2-5 yrs), 2/3 (5-10 yrs), full (10+ yrs). Art. 87 exceptions earn full. "
		"Wage = last actual wage (basic + housing + fixed allowances). Set the Nitaqat target per activity / size band.",
		"social_insurance_scheme": "GOSI",
		"si_min_base": 1500,
		"si_max_base": 45000,
		"si_base_on_full_month": 1,
		"social_insurance_rules": [
			si("GOSI Annuities (insured before 3 Jul 2024)", "Nationals", 9, 9, insured_before="2024-07-03"),
			si("GOSI Annuities (new law)", "Nationals", 9, 9, "New Social Insurance Law, first step",
			   insured_from="2024-07-03", to_date="2025-07-02"),
			si("GOSI Annuities (new law)", "Nationals", 9.5, 9.5, insured_from="2024-07-03",
			   from_date="2025-07-03", to_date="2026-07-02"),
			si("GOSI Annuities (new law)", "Nationals", 10, 10, insured_from="2024-07-03",
			   from_date="2026-07-03", to_date="2027-07-02"),
			si("GOSI Annuities (new law)", "Nationals", 10.5, 10.5, insured_from="2024-07-03",
			   from_date="2027-07-03", to_date="2028-07-02"),
			si("GOSI Annuities (new law)", "Nationals", 11, 11, insured_from="2024-07-03", from_date="2028-07-03"),
			si("SANED (Unemployment)", "Nationals", 0.75, 0.75),
			si("Occupational Hazards", "Nationals", 0, 2),
			si("Occupational Hazards", "Expatriates", 0, 2, "Contributory wage floor SAR 400", min_base=400),
		],
		"annual_leave_days": 21,
		"annual_leave_days_senior": 30,
		"annual_leave_seniority_years": 5,
		"statutory_leaves": [
			leave("Annual Leave", 21, carry=1, notes="Art. 109: 21 days, 30 days after 5 years"),
			leave("Sick Leave - Full Pay", 30, notes="Art. 117: first 30 days full pay"),
			leave("Sick Leave - 75% Pay", 60, ppl=1, fraction=0.75, notes="Next 60 days at 75%"),
			leave("Sick Leave - Unpaid", 30, lwp=1, notes="Next 30 days unpaid"),
			leave("Maternity Leave - Full Pay", 0, notes="Art. 151: 12 weeks full pay"),
			leave("Paternity Leave", 0, notes="Art. 113: 3 days"),
			leave("Marriage Leave", 0, notes="Art. 113: 5 days"),
			leave("Bereavement Leave", 0, notes="Art. 113: 5 days (spouse, parent, child); 3 days (sibling) since Feb 2025"),
			leave("Hajj Leave", 0, after=730, notes="Art. 114: 10-15 days once, after 2 years' service"),
			leave("Iddah Leave", 0, notes="Art. 160: Muslim widow at least 4 months 10 days full pay; non-Muslim widow 15 days"),
			leave("Exam Leave", 0, notes="Art. 115"),
		],
		"wps_format": "Saudi Mudad CSV",
		"wps_notes": "Mudad WPS: upload the payroll file within 30 days (from 1 Mar 2025). Inspection triggers: >20 days late, deductions >50% of wage, no salary for >90 days.",
		"wps_due_days": 30,
		"wps_alert_days_before": 5,
		"max_deduction_percent": 50,
		"nationalisation_wage_basis": "Contributory Wage",
		"part_time_weight": 0.5,
		"count_only_registered_contracts": 1,
		"nationalisation_weights": [
			weight(0, 3000, 0, to_date="2027-04-24"),
			weight(3000, 4000, 0.5, to_date="2027-04-24"),
			weight(4000, 0, 1, to_date="2027-04-24", notes="Full count at SAR 4,000 GOSI wage"),
			weight(0, 4000, 0, from_date="2027-04-25", to_date="2028-04-24",
				   notes="Reported via Qiwa (Okaz): Saudis under SAR 4,000 not counted from Apr 2027; not yet in an official decision"),
			weight(4000, 5000, 0.5, from_date="2027-04-25", to_date="2028-04-24",
				   notes="Half-count band reported, not yet officially published"),
			weight(5000, 0, 1, from_date="2027-04-25", to_date="2028-04-24",
				   notes="Full count at SAR 5,000 from 25 Apr 2027 (HRSD, Oct 2026)"),
			weight(0, 5000, 0, from_date="2028-04-25", notes="Reported, not yet official"),
			weight(5000, 6000, 0.5, from_date="2028-04-25", notes="Half-count band reported, not yet officially published"),
			weight(6000, 0, 1, from_date="2028-04-25", notes="Full count at SAR 6,000 from 25 Apr 2028 (HRSD, Oct 2026)"),
		],
		"final_settlement_days_employer": 7,
		"final_settlement_days_employee": 14,
		"government_fees": [
			fee("Expatriate Levy", 800, notes="SAR 700 where expatriates do not outnumber Saudis. Not charged to licensed "
				"industrial establishments (Cabinet decision, Dec 2025): remove this row for such companies"),
			fee("Iqama Renewal", 650, "Annual", notes="Widely published rate; no 2025-2026 change found"),
		],
	},
	{
		"country": "Qatar",
		"currency": "QAR",
		"national_label": "Qatari",
		"labour_law_reference": "Labour Law No. 14 of 2004 as amended (incl. Law No. 18 of 2020, minimum wage Law No. 17 of 2020)",
		"max_weekly_hours": 48,
		"max_daily_hours": 8,
		"ramadan_daily_hours": 6,
		"overtime_rate": 1.25,
		"overtime_wage_basis": "Basic",
		"max_overtime_hours_per_year": 0,
		"max_total_daily_hours": 10,
		"overtime_rate_night": 1.5,
		"overtime_rate_rest_day": 1.5,
		"overtime_rate_public_holiday": 1.5,
		"nationalization_program": "Qatarization",
		"nationalization_target": 0,
		"nationalization_min_headcount": 1,
		"count_gcc_as_nationals": 0,
		"max_probation_days": 180,
		"probation_notice_days": 0,
		"notice_period_days": 30,
		"employee_notice_days": 30,
		"notice_period_days_senior": 60,
		"notice_seniority_years": 2,
		"contract_notes": "Art. 49: 1 month with up to 2 years' service, 2 months after. Probation: employer 1 month; employee 1 month (moving employer) or 2 months (leaving Qatar).",
		"gratuity_applies_to": "Expatriates",
		"min_service_years": 1,
		"cap_months": 0,
		"month_days_divisor": 30,
		"year_days": 365,
		"exclude_unpaid_leave": 1,
		"gratuity_slabs": slabs((0, 0, 21)),
		"resignation_factors": [],
		"gratuity_notes": "Art. 54: at least 3 weeks' basic wage per year of service after 1 year; pro rata for part years. "
		"Notice: 1 month (<= 5 yrs) or 2 months (> 5 yrs) for employer termination.",
		"social_insurance_scheme": "GRSIA",
		"si_min_base": 0,
		"si_max_base": 100000,
		"si_base_on_full_month": 1,
		"social_insurance_rules": [
			si("GRSIA Pension", "Nationals", 7, 14,
			   "Law 1/2022 (from 3 Jan 2023). Contributory wage = basic + social allowance + housing allowance; set Maximum Amount "
			   "Counted = 6,000 on the housing component. Cap QAR 100,000. GCC nationals contribute at home-country rates."),
		],
		"annual_leave_days": 21,
		"annual_leave_days_senior": 28,
		"annual_leave_seniority_years": 5,
		"statutory_leaves": [
			leave("Annual Leave", 21, carry=1, notes="Art. 79: 3 weeks; 4 weeks after 5 years"),
			leave("Sick Leave - Full Pay", 14, after=90, notes="Art. 82: first 2 weeks full pay (after 3 months)"),
			leave("Sick Leave - Half Pay", 28, ppl=1, fraction=0.5, after=90, notes="Next 4 weeks half pay"),
			leave("Sick Leave - Unpaid", 42, lwp=1, after=90, notes="Next 6 weeks unpaid"),
			leave("Maternity Leave - Full Pay", 0, after=365, notes="Art. 96: 50 days full pay after 1 year"),
			leave("Hajj Leave", 0, notes="Art. 84: up to 20 days unpaid, once"),
		],
		"wps_format": "Qatar SIF",
		"wps_notes": "Ministry of Labour WPS (SIF v1). File through the employer's bank.",
		"wps_due_days": 7,
		"max_deduction_percent": 50,
		"max_overtime_hours_per_day": 2,
		"night_start": "21:00:00",
		"night_end": "06:00:00",
		"minimum_wage_rules": [
			minwage("All Employees", 1000, "Basic", notes="Law 17/2020; plus QAR 500 housing and QAR 300 food unless provided in kind"),
		],
		"final_settlement_days_employer": 1,
		"final_settlement_days_employee": 1,
		"forfeit_gratuity_without_notice": 1,
	},
	{
		"country": "Kuwait",
		"currency": "KWD",
		"national_label": "Kuwaiti",
		"labour_law_reference": "Private Sector Labour Law No. 6 of 2010 as amended",
		"max_weekly_hours": 48,
		"max_daily_hours": 8,
		"ramadan_daily_hours": 6,
		"overtime_rate": 1.25,
		"overtime_wage_basis": "Gross",
		"max_overtime_hours_per_year": 180,
		"max_total_daily_hours": 0,
		"overtime_notes": "Art. 66: 2 h/day, max 3 days a week, 90 days and 180 h a year.",
		"overtime_rate_night": 1.25,
		"overtime_rate_rest_day": 1.5,
		"overtime_rate_public_holiday": 2.0,
		"nationalization_program": "Kuwaitization",
		"nationalization_target": 0,
		"nationalization_min_headcount": 1,
		"count_gcc_as_nationals": 0,
		"max_probation_days": 100,
		"probation_notice_days": 0,
		"notice_period_days": 90,
		"employee_notice_days": 90,
		"notice_period_days_senior": 0,
		"notice_seniority_years": 0,
		"contract_notes": 'Probation up to 100 working days (Art. 32). Notice 3 months for monthly-paid, 1 month for others (Art. 44).',
		"gratuity_applies_to": "All Employees",
		"min_service_years": 0,
		"cap_months": 18,
		"month_days_divisor": 26,
		"year_days": 365,
		"exclude_unpaid_leave": 1,
		"gratuity_slabs": slabs((0, 5, 15), (5, 0, 30)),
		"resignation_factors": factors((0, 3, 0), (3, 5, 0.5), (5, 10, 0.6667), (10, 0, 1)),
		"gratuity_notes": "Art. 51: 15 days' remuneration per year for the first 5 years, one month thereafter, capped at 1.5 years' "
		"remuneration (monthly paid daily rate = monthly / 26). Art. 53: resignation 1/2 (3-5 yrs), 2/3 (5-10 yrs), full (10+).",
		"social_insurance_scheme": "PIFSS",
		"si_min_base": 230,
		"si_max_base": 2750,
		"si_base_on_full_month": 1,
		"social_insurance_rules": [
			si("PIFSS (up to KWD 2,750)", "Nationals", 8, 11.5, "Basic + supplementary bands"),
			si("PIFSS additional 2.5% (up to KWD 1,500)", "Nationals", 2.5, 0, "Since 1 Jan 2015", max_base=1500),
		],
		"annual_leave_days": 30,
		"leave_wage_gross": 1,  # Art. 55 wage incl. periodic allowances; Art. 73 cash equivalent
		"annual_leave_days_senior": 30,
		"annual_leave_seniority_years": 0,
		"statutory_leaves": [
			leave("Annual Leave", 30, carry=1, after=180, notes="Art. 70 (Law 85/2017): 30 working days, usable after 6 months"),
			leave("Sick Leave - Full Pay", 15, notes="Art. 69: 15 days full"),
			leave("Sick Leave - 75% Pay", 10, ppl=1, fraction=0.75),
			leave("Sick Leave - Half Pay", 10, ppl=1, fraction=0.5),
			leave("Sick Leave - 25% Pay", 10, ppl=1, fraction=0.25),
			leave("Sick Leave - Unpaid", 30, lwp=1),
			leave("Maternity Leave - Full Pay", 0, notes="Art. 24: 70 days full pay"),
			leave("Hajj Leave", 0, after=730, notes="Art. 76: 21 days paid once, after 2 years"),
			leave("Bereavement Leave", 0, notes="Art. 78: 3 days"),
			leave("Iddah Leave", 0, notes="Art. 78: Muslim widow 4 months 10 days"),
		],
		"wps_format": "Kuwait Bank Salary Excel",
		"wps_notes": "Salaries by local bank transfer by the 5th; must match the work-permit salary. Banks report transfers to PAM's "
		"AS'HAL portal (mandatory from 1 Nov 2025), where shortfalls need a justification. The file follows ABK's Salary "
		"System Excel (Employee_Salary_Details sheet); press 'Validate the Input Data' in ABK's template to get the Hash "
		"Total. The PAM (MOSAL) file number and salary month are entered on ABK's portal. Other banks use their own layouts.",
		"wps_due_days": 5,
		"wps_alert_days_before": 2,
		"max_overtime_hours_per_day": 2,
		"minimum_wage_rules": [minwage("All Employees", 75, notes="Ministerial decision 2017")],
		"notice_period_days_non_monthly": 30,
	},
	{
		"country": "Bahrain",
		"currency": "BHD",
		"national_label": "Bahraini",
		"labour_law_reference": "Labour Law for the Private Sector No. 36 of 2012 as amended",
		"max_weekly_hours": 48,
		"max_daily_hours": 8,
		"ramadan_daily_hours": 6,
		"overtime_rate": 1.25,
		"overtime_wage_basis": "Basic",
		"max_overtime_hours_per_year": 0,
		"max_total_daily_hours": 10,
		"overtime_notes": "Art. 53: total working time up to 10 h a day. Overtime wage basis unconfirmed (law says wage).",
		"overtime_rate_night": 1.5,
		"overtime_rate_rest_day": 1.5,
		"overtime_rate_public_holiday": 1.5,
		"nationalization_program": "Bahrainization",
		"nationalization_target": 0,
		"nationalization_min_headcount": 1,
		"count_gcc_as_nationals": 0,
		"max_probation_days": 90,
		"probation_notice_days": 1,
		"notice_period_days": 30,
		"employee_notice_days": 30,
		"notice_period_days_senior": 0,
		"notice_seniority_years": 0,
		"contract_notes": 'Probation max 3 months (6 for designated occupations), 1 day notice. Notice at least 30 days (Art. 99).',
		"gratuity_applies_to": "Expatriates",
		"min_service_years": 0,
		"cap_months": 0,
		"month_days_divisor": 30,
		"year_days": 365,
		"exclude_unpaid_leave": 1,
		"gratuity_service_until": "2024-03-01",
		"gratuity_slabs": slabs((0, 3, 15), (3, 0, 30)),
		"resignation_factors": [],
		"gratuity_notes": "Art. 116: half month's wage per year for the first 3 years, one month thereafter. "
		"Since 1 Mar 2024 SIO pays expatriate end-of-service for later service (funded by the 4.2% / 8.4% "
		"contribution); the employer still owes service before that date, which this rule calculates.",
		"social_insurance_scheme": "SIO",
		"si_min_base": 0,
		"si_max_base": 4000,
		"si_base_on_full_month": 1,
		"social_insurance_rules": [
			si("SIO Pension (employee)", "Nationals", 7, 0, "Law 14/2022"),
			si("SIO Pension (employer)", "Nationals", 0, 14, from_date="2025-01-01", to_date="2025-12-31"),
			si("SIO Pension (employer)", "Nationals", 0, 15, "Employer total 18% with injury",
			   from_date="2026-01-01", to_date="2026-12-31"),
			si("SIO Pension (employer)", "Nationals", 0, 16, from_date="2027-01-01", to_date="2027-12-31"),
			si("SIO Pension (employer)", "Nationals", 0, 17, from_date="2028-01-01"),
			si("SIO Unemployment", "All Employees", 1, 0,
			   "Decree-Law 78/2006 Art. 6: employer 1% is paid by the Labour Fund for private-sector staff; government adds 1%"),
			si("SIO Employment Injury", "All Employees", 0, 3),
			si("SIO Expat End of Service", "Expatriates", 0, 4.2, "From 1 Mar 2024, first 3 years of service",
			   from_date="2024-03-01", service_years_to=3),
			si("SIO Expat End of Service", "Expatriates", 0, 8.4, "From 1 Mar 2024, after 3 years of service",
			   from_date="2024-03-01", service_years_from=3),
		],
		"annual_leave_days": 30,
		"annual_leave_days_senior": 30,
		"annual_leave_seniority_years": 0,
		"statutory_leaves": [
			leave("Annual Leave", 30, carry=1, notes="Art. 58: 30 days (2.5 days/month)"),
			leave("Sick Leave - Full Pay", 15, carry=1, max_carry=240, notes="Art. 65: 15 days full; unused sick leave carries forward up to 240 days"),
			leave("Sick Leave - Half Pay", 20, ppl=1, fraction=0.5),
			leave("Sick Leave - Unpaid", 20, lwp=1),
			leave("Maternity Leave - Full Pay", 0, notes="Art. 32: 60 days full pay (+15 unpaid)"),
			leave("Paternity Leave", 0, notes="1 day"),
			leave("Hajj Leave", 0, after=1825, notes="Art. 67: 14 days paid once, after 5 consecutive years"),
			leave("Bereavement Leave", 0, notes="Art. 63: 3 days; Muslim widow 1 month paid + iddah"),
		],
		"wps_format": "Bahrain LMRA Excel",
		"wps_notes": "Enhanced WPS: the Wages Responsible Person (or a Maker) uploads LMRA's salary file (Excel, max 1,000 rows) in EMS; "
		"a Checker approves; payment goes via BENEFIT to the bank. Deductions incl. SIO are netted from Fixed Salary (LMRA FAQ 51). "
		"Deadline set to the end of the following month (penalty threshold per PwC); LMRA has not published a fixed day. "
		"Non-payment or partial payment needs a justification in the portal.",
		"wps_due_days": 30,
		"wps_alert_days_before": 5,
		"max_overtime_hours_per_day": 2,
		"night_start": "19:00:00",
		"night_end": "07:00:00",
		"final_settlement_days_employee": 7,
		"government_fees": bahrain_fees(),
	},
	{
		"country": "Oman",
		"currency": "OMR",
		"national_label": "Omani",
		"labour_law_reference": "Labour Law (Royal Decree 53/2023) and Social Protection Law (Royal Decree 52/2023)",
		"max_weekly_hours": 40,
		"max_daily_hours": 8,
		"ramadan_daily_hours": 6,
		"overtime_rate": 1.25,
		"overtime_wage_basis": "Basic",
		"max_overtime_hours_per_year": 0,
		"max_total_daily_hours": 12,
		"overtime_notes": "Art. 71-72: total hours up to 12 a day; ordered overtime pays more (+50% day, +75% night, +200% rest day).",
		"max_overtime_hours_per_day": 4,
		"overtime_rate_night": 1.5,
		"overtime_rate_rest_day": 2.0,
		"overtime_rate_public_holiday": 2.0,
		"nationalization_program": "Omanization",
		"nationalization_target": 0,
		"nationalization_min_headcount": 1,
		"count_gcc_as_nationals": 0,
		"max_probation_days": 90,
		"probation_notice_days": 7,
		"notice_period_days": 30,
		"employee_notice_days": 30,
		"notice_period_days_senior": 0,
		"notice_seniority_years": 0,
		"contract_notes": "Art. 37: probation max 3 months (monthly-paid) or 2 months (others), 7 days' notice. Notice 30 days monthly-paid, 15 days others.",
		"gratuity_applies_to": "Expatriates",
		"min_service_years": 0,
		"cap_months": 0,
		"month_days_divisor": 30,
		"year_days": 365,
		"exclude_unpaid_leave": 1,
		"gratuity_slabs": slabs((0, 0, 30)),
		"resignation_factors": [],
		"gratuity_notes": "Art. 61 (2023 law): one month's basic wage per year for non-Omanis. Service before 2023 under "
		"the old law (15 days for the first 3 years) may need a manual adjustment. Expat end-of-service savings "
		"(9% of basic wage, employer) replace this from the date set by the SPF board, no later than 19 Jul 2027.",
		"social_insurance_scheme": "SPF",
		"si_min_base": 0,
		"si_max_base": 3000,
		"si_base_on_full_month": 1,
		"social_insurance_rules": [
			si("SPF Old-Age, Disability & Death", "Nationals", 7.5, 11, "From 1 Jan 2024"),
			si("SPF Job Security", "Nationals", 0.5, 0.5),
			si("SPF Work Injury", "Nationals", 0, 1),
			si("SPF Work Injury", "Expatriates", 0, 1, from_date="2028-07-19"),
			si("SPF Maternity & Paternity", "All Employees", 0, 1, from_date="2024-07-19"),
			si("SPF Sick & Extraordinary Leave", "All Employees", 0, 1, "SPF Decision 13/2026", from_date="2026-07-19"),
			si("SPF Expatriate Savings Scheme", "Expatriates", 0, 9,
			   "Replaces gratuity for later service. Start date is set by the SPF board, no later than 19 Jul 2027: "
			   "adjust Effective From", from_date="2027-07-19", basic_wage_only=1),
		],
		"annual_leave_days": 30,
		"leave_wage_gross": 1,
		"annual_leave_days_senior": 30,
		"annual_leave_seniority_years": 0,
		"statutory_leaves": [
			leave("Annual Leave", 30, carry=1, after=180, notes="Art. 67: 30 days after 6 months"),
			leave("Sick Leave - Full Pay", 21, notes="Art. 70: up to 182 days/yr, tiered: first 21 days full"),
			leave("Sick Leave - 75% Pay", 14, ppl=1, fraction=0.75),
			leave("Sick Leave - Half Pay", 35, ppl=1, fraction=0.5),
			leave("Sick Leave - 35% Pay", 112, ppl=1, fraction=0.35),
			leave("Maternity Leave - Full Pay", 0, notes="Art. 79: 98 days full pay"),
			leave("Paternity Leave", 0, notes="7 days within 98 days of birth"),
			leave("Marriage Leave", 0, notes="3 days once"),
			leave("Bereavement Leave", 0, notes="3 days (parent, grandparent, sibling); 10 days (wife, child); widow 130 days (Muslim) / 14 days (non-Muslim)"),
			leave("Patient Accompaniment Leave", 0, notes="Art. 84: 15 days"),
			leave("Hajj Leave", 0, after=365, notes="15 days once, after 1 year"),
		],
		"wps_format": "Oman WPS CSV",
		"wps_notes": "CBO/MOL WPS: wages within 3 days of the period end (Art. 90). One file per month and payment type; amounts in 3 decimals.",
		"wps_due_days": 3,
		"night_start": "21:00:00",
		"night_end": "05:00:00",
		"minimum_wage_rules": [
			minwage("Nationals", 325, notes="Omani minimum wage"),
			minwage("Nationals", 225, "Basic", notes="Omani minimum basic"),
		],
		"notice_period_days_non_monthly": 15,
		"max_probation_days_non_monthly": 60,
		"increment_applies_to": "Nationals",
		"increment_min_service_months": 6,
		"increment_rules": [
			{"rating": "Excellent", "min_score": 4.5, "increment_percent": 5},
			{"rating": "Very Good", "min_score": 3.5, "increment_percent": 4},
			{"rating": "Good", "min_score": 2.5, "increment_percent": 3},
			{"rating": "Acceptable", "min_score": 1.5, "increment_percent": 2},
			{"rating": "Weak", "min_score": 0, "increment_percent": 0},
		],
		"increment_notes": "Ministerial Decision 317/2025 (from 1 Jan 2026): increment on basic by performance rating. "
		"Score bands assume HRMS appraisal scores of 0-5; adjust to your rating scale.",
	},
]


DOCUMENT_TYPES = [
	# (name, country, mandatory_for, has_expiry, reminder_days)
	("Passport", None, "Non-Nationals", 1, "180,90,30"),
	("Residence Visa", None, "Non-Nationals", 1, "60,30,15,7,0"),
	("Work Permit", None, "Non-Nationals", 1, "60,30,15,7,0"),
	("Health Insurance Card", None, "All Employees", 1, "30,7,0"),
	("Medical Fitness Certificate", None, None, 1, "30,7"),
	("Employment Contract", None, "All Employees", 1, "90,60,30"),
	("Driving License", None, None, 1, "30,7"),
	("ILOE Unemployment Insurance", "United Arab Emirates", "All Employees", 1, "30,7,0"),
	("Emirates ID", "United Arab Emirates", "All Employees", 1, None),
	("UAE Labour Card", "United Arab Emirates", "Non-Nationals", 1, None),
	("Iqama", "Saudi Arabia", "Non-Nationals", 1, None),
	("Saudi National ID", "Saudi Arabia", "Nationals", 1, None),
	("Qatar ID (QID)", "Qatar", "All Employees", 1, None),
	("Kuwait Civil ID", "Kuwait", "All Employees", 1, None),
	("Bahrain CPR", "Bahrain", "All Employees", 1, None),
	("Oman Resident Card", "Oman", "Non-Nationals", 1, None),
	("Oman National ID", "Oman", "Nationals", 1, None),
]


# Disciplinary time limits and fine cap (0 = not checked). Sources differ for some countries;
# the stricter figure is used and the notes say so.
DISCIPLINE = {
	"United Arab Emirates": {
		"discipline_charge_days": 30, "discipline_penalty_days": 0, "discipline_max_fine_days": 5,
		"discipline_notes": "Cabinet Resolution 1/2022: no charge more than 30 days after the violation is discovered. "
		"Decree-Law 33/2021 Art. 39: penalties from written notice to dismissal; fine commonly cited as up to 5 days' wage. "
		"Art. 40: suspension during investigation up to 30 days at half pay.",
	},
	"Saudi Arabia": {
		"discipline_charge_days": 30, "discipline_penalty_days": 30, "discipline_max_fine_days": 5,
		"discipline_notes": "Art. 71: no charge after 30 days from discovery; no penalty more than 30 days after the "
		"investigation ends; written charge and hearing first. Art. 70: fines up to 5 days' wage a month. "
		"Art. 72: written notice of the penalty.",
	},
	"Qatar": {
		"discipline_charge_days": 15, "discipline_penalty_days": 0, "discipline_max_fine_days": 5,
		"discipline_notes": "Law 14/2004 disciplinary chapter: no charge more than 15 days after the employer learns of it "
		"(commentary; check the text). Fines up to 5 days' wage a month.",
	},
	"Kuwait": {
		"discipline_charge_days": 0, "discipline_penalty_days": 0, "discipline_max_fine_days": 0,
		"discipline_notes": "Set from your approved penalties regulation; no statutory defaults loaded.",
	},
	"Bahrain": {
		"discipline_charge_days": 0, "discipline_penalty_days": 0, "discipline_max_fine_days": 0,
		"discipline_notes": "Set from your penalties regulation; no statutory defaults loaded.",
	},
	"Oman": {
		"discipline_charge_days": 15, "discipline_penalty_days": 30, "discipline_max_fine_days": 5,
		"discipline_notes": "RD 53/2023: sources give 15 or 30 days from discovery to charge and 30 or 60 days from proof "
		"to penalty; the stricter figures are loaded. Fines up to 5 days' wage a month. Employers with 25+ workers need "
		"a Ministry-approved penalties regulation.",
	},
}
for _rule in COUNTRY_RULES:
	_rule.update(DISCIPLINE[_rule["country"]])
