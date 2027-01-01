"""Demo data for all six GCC countries.

	bench --site <site> execute gcc_hr_compliance.setup.demo.create_demo_data

Creates one "GCC Demo ..." company per country (existing companies are not touched),
with a full salary component set, salary structures, employees (nationals, GCC
nationals and expatriates), compliance documents, three monthly Payroll Entries
(salary slips + accrual journal entries), gratuity calculations and WPS files. Safe to re-run: existing records are skipped.
Meant for local / test sites only.
"""

import frappe
from frappe.utils import add_days, add_months, get_last_day, getdate, today

MONTHS = ["2026-09-01", "2026-10-01", "2026-11-01"]

# fixed monthly earnings in the salary structure: (component, abbr, WPS category, formula on gross "base")
EARNINGS = [
	("Basic", "B", "Basic", "base * .50"),
	("Housing Allowance", "HRA", "Housing", "base * .25"),
	("Transport Allowance", "TA", "Transport", "base * .10"),
	("Food Allowance", "FA", "Food", "base * .05"),
	("Phone Allowance", "PA", "Other Fixed", "base * .03"),
	("Other Allowance", "OA", "Other Fixed", "base * .07"),
]
FIXED_ALLOWANCES = [e[0] for e in EARNINGS]
# paid / recovered through Additional Salary, plus the social insurance deductions the app adds
OTHER_COMPONENTS = [
	("Overtime", "OT", "Earning", "Variable"),
	("Performance Bonus", "PB", "Earning", "Variable"),
	("Salary Advance Deduction", "SAD", "Deduction", None),
	("End of Service Gratuity", "EOSG", "Earning", "Variable"),  # one-off, never regular pay
	("GPSSA Employee", "GPSSA", "Deduction", None),
	("GOSI Employee", "GOSI", "Deduction", None),
	("GRSIA Employee", "GRSIA", "Deduction", None),
	("PIFSS Employee", "PIFSS", "Deduction", None),
	("SIO Employee", "SIO", "Deduction", None),
	("SPF Employee", "SPF", "Deduction", None),
	("Disciplinary Fine", "DFINE", "Deduction", None),
]


COMPANIES = {
	"United Arab Emirates": {
		"company_name": "GCC Demo UAE LLC", "abbr": "GDAE", "currency": "AED", "weekend": ("Saturday", "Sunday"),
		"wps": {"gcc_employer_id": "1000000123456", "gcc_wps_bank_routing_code": "803320101",
				"gcc_wps_bank_short_name": "ENBD", "gcc_wps_employer_iban": "AE070260001015012345678",
				"gcc_social_insurance_employer_no": "GPSSA-77812"},
		"si_component": "GPSSA Employee",
		"gratuity_base": ["Basic"], "si_base": ["Basic", "Housing Allowance"],
		"residence_doc": "Emirates ID", "extra_docs": ["UAE Labour Card"],
		"national_names": [("Mohammed", "Al Mansoori", "Male"), ("Fatima", "Al Ketbi", "Female")],
		"gcc": ("Oman", "Salim", "Al Harthy", "Male"),
		"salary": (9000, 32000),
	},
	"Saudi Arabia": {
		"company_name": "GCC Demo KSA Co", "abbr": "GDSA", "currency": "SAR", "weekend": ("Friday", "Saturday"),
		"wps": {"gcc_employer_id": "7001234567", "gcc_wps_bank_short_name": "RJHI",
				"gcc_wps_employer_iban": "SA0380000000608010167519", "gcc_social_insurance_employer_no": "GOSI-5512093"},
		"si_component": "GOSI Employee",
		"gratuity_base": FIXED_ALLOWANCES, "si_base": ["Basic", "Housing Allowance"],
		"residence_doc": "Iqama", "national_doc": "Saudi National ID", "extra_docs": [],
		"national_names": [("Abdullah", "Al Qahtani", "Male"), ("Noura", "Al Shehri", "Female")],
		"gcc": ("Bahrain", "Hamad", "Al Khalifa", "Male"),
		"salary": (8000, 35000),
	},
	"Qatar": {
		"company_name": "GCC Demo Qatar WLL", "abbr": "GDQA", "currency": "QAR", "weekend": ("Friday", "Saturday"),
		"wps": {"gcc_employer_id": "12345678", "gcc_wps_payer_id": "28463400000", "gcc_wps_bank_short_name": "QNB",
				"gcc_wps_employer_iban": "QA58QNBA000000000000693123456"},
		"si_component": "GRSIA Employee",
		"gratuity_base": ["Basic"], "si_base": ["Basic", "Housing Allowance"],
		"si_limits": {"Housing Allowance": 6000},  # GRSIA counts housing up to QAR 6,000
		"residence_doc": "Qatar ID (QID)", "extra_docs": [],
		"national_names": [("Khalid", "Al Thani", "Male"), ("Maryam", "Al Kuwari", "Female")],
		"gcc": ("Kuwait", "Fahad", "Al Sabah", "Male"),
		"salary": (8000, 30000),
	},
	"Kuwait": {
		"company_name": "GCC Demo Kuwait WLL", "abbr": "GDKW", "currency": "KWD", "weekend": ("Friday", "Saturday"),
		"wps": {"gcc_employer_id": "KW-55555", "gcc_wps_bank_short_name": "NBK",
				"gcc_wps_employer_iban": "KW81CBKU0000000000001234560101"},
		"si_component": "PIFSS Employee",
		"gratuity_base": FIXED_ALLOWANCES, "si_base": ["Basic"],
		"residence_doc": "Kuwait Civil ID", "extra_docs": [],
		"national_names": [("Yousef", "Al Mutairi", "Male"), ("Dana", "Al Ajmi", "Female")],
		"gcc": ("Saudi Arabia", "Turki", "Al Otaibi", "Male"),
		"salary": (600, 2800),
	},
	"Bahrain": {
		"company_name": "GCC Demo Bahrain WLL", "abbr": "GDBH", "currency": "BHD", "weekend": ("Friday", "Saturday"),
		"wps": {"gcc_employer_id": "CR-123456", "gcc_wps_bank_short_name": "NBB",
				"gcc_wps_employer_iban": "BH67BMAG00001299123456", "gcc_social_insurance_employer_no": "SIO-44122"},
		"si_component": "SIO Employee",
		"gratuity_base": ["Basic", "Housing Allowance"], "si_base": ["Basic", "Housing Allowance"],
		"residence_doc": "Bahrain CPR", "extra_docs": [],
		"national_names": [("Ali", "Al Jishi", "Male"), ("Zainab", "Al Mahmood", "Female")],
		"gcc": ("Qatar", "Jassim", "Al Marri", "Male"),
		"salary": (500, 2500),
	},
	"Oman": {
		"company_name": "GCC Demo Oman LLC", "abbr": "GDOM", "currency": "OMR", "weekend": ("Friday", "Saturday"),
		"wps": {"gcc_employer_id": "1234567", "gcc_wps_bank_short_name": "BMCT",
				"gcc_wps_employer_iban": "OM810180000001299123456", "gcc_social_insurance_employer_no": "SPF-90871"},
		"si_component": "SPF Employee",
		"gratuity_base": ["Basic"], "si_base": ["Basic", "Housing Allowance"],
		"residence_doc": "Oman Resident Card", "national_doc": "Oman National ID", "extra_docs": [],
		"national_names": [("Said", "Al Busaidi", "Male"), ("Aisha", "Al Balushi", "Female")],
		"gcc": ("United Arab Emirates", "Rashid", "Al Nuaimi", "Male"),
		"salary": (500, 3000),
	},
}

EXPATS = [
	("India", "Arjun", "Menon", "Male"),
	("Philippines", "Maria", "Santos", "Female"),
	("Egypt", "Omar", "Hassan", "Male"),
	("Pakistan", "Imran", "Qureshi", "Male"),
]

# (years of service at 30 Nov 2026, salary position 0..1)
SERVICE_PROFILE = [12.5, 3.2, 7.1, 0.6, 4.6, 1.8, 15.2]



# country code, bank prefix, total BBAN length (IBAN length - 4)
IBAN_FORMAT = {
	"United Arab Emirates": ("AE", "026", 19),
	"Saudi Arabia": ("SA", "80", 20),
	"Qatar": ("QA", "QNBA", 25),
	"Kuwait": ("KW", "NBOK", 26),
	"Bahrain": ("BH", "NBOB", 18),
	"Oman": ("OM", "018", 19),
}


def make_iban(country, seq):
	"""Checksum-valid dummy IBAN (ISO 13616 mod-97)."""
	code, bank, length = IBAN_FORMAT[country]
	bban = bank + str(seq).zfill(length - len(bank))
	digits = "".join(str(int(c, 36)) for c in bban + code + "00")
	return f"{code}{98 - int(digits) % 97:02d}{bban}"


def log(msg):
	print(msg)


def create_demo_data():
	frappe.flags.mute_emails = True
	frappe.db.set_single_value("Payroll Settings", "email_salary_slip_to_employee", 0)
	make_salary_components()
	frappe.db.set_single_value("GCC HR Settings", "gratuity_salary_component", "End of Service Gratuity")

	for country, cfg in COMPANIES.items():
		log(f"== {country}")
		company = make_company(country, cfg)
		configure_country_rule(country, cfg)
		set_component_accounts(company, cfg)
		structure = make_salary_structure(company, cfg)
		employees = make_employees(country, cfg, company)
		assign_structure(company, cfg, employees, structure)
		set_contract_flags(country, employees)
		make_documents(country, cfg, employees)
		reset_standalone_payroll(company)
		make_payroll(company, cfg, employees)
		make_gratuity(company, employees, country)
		make_wps_files(company)
		make_overtime_hours(country, company, employees)
		make_benefits(country, cfg, company, employees)
		make_lifecycle(country, cfg, company, employees)
		if country == "Oman":
			make_appraisals(company, cfg, employees)
		# Checkpoint after each country: this is a long `bench execute` script, not a web request;
		# keep prior countries' data if a later one fails.
		frappe.db.commit()  # nosemgrep: frappe-manual-commit
	log("Demo data ready.")


# --------------------------------------------------------------------------- masters


def make_salary_components():
	for name, abbr, category, _formula in EARNINGS:
		upsert_component(name, abbr, "Earning", category)
	for name, abbr, ctype, category in OTHER_COMPONENTS:
		upsert_component(name, abbr, ctype, category)
	frappe.db.set_value("Salary Component", "Overtime", "gcc_variable_pay_type", "Overtime")
	frappe.db.set_value("Salary Component", "Salary Advance Deduction", "gcc_deduction_reason", "04 - Advance Payment")
	for name, arabic in ARABIC_COMPONENT_NAMES.items():
		if frappe.db.exists("Salary Component", name):
			frappe.db.set_value("Salary Component", name, "gcc_component_name_ar", arabic)


ARABIC_COMPONENT_NAMES = {
	"Basic": "الراتب الأساسي",
	"Housing Allowance": "بدل السكن",
	"Transport Allowance": "بدل النقل",
	"Food Allowance": "بدل الطعام",
	"Phone Allowance": "بدل الهاتف",
	"Other Allowance": "بدلات أخرى",
	"Overtime": "العمل الإضافي",
	"Performance Bonus": "مكافأة الأداء",
	"Salary Advance Deduction": "خصم سلفة الراتب",
	"End of Service Gratuity": "مكافأة نهاية الخدمة",
	"Disciplinary Fine": "غرامة تأديبية",
	**{f"{scheme} Employee": "اشتراك التأمينات الاجتماعية - حصة الموظف"
	   for scheme in ("GPSSA", "GOSI", "GRSIA", "PIFSS", "SIO", "SPF")},
}


def upsert_component(name, abbr, ctype, category):
	if frappe.db.exists("Salary Component", name):
		frappe.db.set_value("Salary Component", name, "gcc_wps_category", category)
		return
	frappe.get_doc(
		{
			"doctype": "Salary Component",
			"salary_component": name,
			"salary_component_abbr": abbr,
			"type": ctype,
			"depends_on_payment_days": 1 if ctype == "Earning" and name not in ("Overtime", "Performance Bonus", "End of Service Gratuity") else 0,
			"gcc_wps_category": category,
		}
	).insert()


def make_company(country, cfg):
	name = cfg["company_name"]
	frappe.db.set_value("Currency", cfg["currency"], "enabled", 1)
	if not frappe.db.exists("Company", name):
		frappe.get_doc(
			{
				"doctype": "Company",
				"company_name": name,
				"abbr": cfg["abbr"],
				"default_currency": cfg["currency"],
				"country": country,
				"create_chart_of_accounts_based_on": "Standard Template",
				"chart_of_accounts": "Standard",
			}
		).insert()
		log(f"  company {name}")
	company = frappe.get_doc("Company", name)
	company.update(cfg["wps"])
	company.gcc_wps_employer_iban = make_iban(country, 1299123456)
	company.default_holiday_list = make_holiday_list(name, cfg["weekend"])
	assign_holiday_list(name, company.default_holiday_list)
	if not company.default_payroll_payable_account:
		company.default_payroll_payable_account = frappe.db.get_value(
			"Account", {"company": name, "account_name": "Payroll Payable"}
		)
	# HRMS v16 requires the payroll payable account to be of type Payable
	if company.default_payroll_payable_account and not frappe.db.get_value(
		"Account", company.default_payroll_payable_account, "account_type"
	):
		frappe.db.set_value("Account", company.default_payroll_payable_account, "account_type", "Payable")
	company.save()
	return name


def assign_holiday_list(company, holiday_list):
	"""HRMS v16 resolves holidays through Holiday List Assignment, not the company default."""
	if not frappe.db.exists("DocType", "Holiday List Assignment"):
		return
	if frappe.db.exists(
		"Holiday List Assignment", {"applicable_for": "Company", "assigned_to": company, "docstatus": 1}
	):
		return
	frappe.get_doc(
		{
			"doctype": "Holiday List Assignment",
			"applicable_for": "Company",
			"assigned_to": company,
			"holiday_list": holiday_list,
			"from_date": "2026-01-01",
		}
	).insert().submit()


def make_holiday_list(company, weekend):
	name = f"{company} 2026"
	if frappe.db.exists("Holiday List", name):
		return name
	hl = frappe.get_doc(
		{"doctype": "Holiday List", "holiday_list_name": name, "from_date": "2026-01-01", "to_date": "2026-12-31"}
	)
	for day in weekend:
		hl.weekly_off = day
		hl.get_weekly_off_dates()
	hl.insert()
	return name


def configure_country_rule(country, cfg):
	rule = frappe.get_doc("GCC Country Rule", country)
	rule.set("gratuity_base_components", [{"salary_component": c} for c in cfg["gratuity_base"]])
	rule.set(
		"social_insurance_base_components",
		[{"salary_component": c, "max_amount": cfg.get("si_limits", {}).get(c, 0)} for c in cfg["si_base"]],
	)
	for row in rule.social_insurance_rules:
		if row.employee_rate:
			row.salary_component = cfg["si_component"]
	rule.save()
	try:
		rule.create_leave_types_and_policy()
	except frappe.ValidationError as e:
		log(f"  leave policy skipped: {e}")


def make_salary_structure(company, cfg):
	name = f"{cfg['abbr']} GCC Structure 2026"
	if frappe.db.exists("Salary Structure", name):
		return name
	frappe.get_doc(
		{
			"doctype": "Salary Structure",
			"name": name,
			"__newname": name,
			"company": company,
			"currency": cfg["currency"],
			"payroll_frequency": "Monthly",
			"is_active": "Yes",
			"earnings": [
				{"salary_component": n, "abbr": a, "amount_based_on_formula": 1, "formula": f}
				for n, a, _c, f in EARNINGS
			],
		}
	).insert().submit()
	return name


# --------------------------------------------------------------------------- people


def make_employees(country, cfg, company):
	people = [(country, *n) for n in cfg["national_names"]] + [cfg["gcc"]] + EXPATS
	departments = frappe.get_all("Department", {"company": company, "is_group": 0}, pluck="name") or [None]
	employees = []
	for i, (nationality, first, last, gender) in enumerate(people):
		existing = frappe.db.get_value("Employee", {"company": company, "first_name": first, "last_name": last})
		if existing:
			employees.append(frappe.get_doc("Employee", existing))
			continue
		years = SERVICE_PROFILE[i % len(SERVICE_PROFILE)]
		doj = add_days(getdate("2026-11-30"), -int(years * 365))
		emp = frappe.get_doc(
			{
				"doctype": "Employee",
				"first_name": first,
				"last_name": last,
				"gender": gender,
				"date_of_birth": add_days(doj, -int((26 + i * 3) * 365)),
				"date_of_joining": doj,
				"company": company,
				"department": departments[i % len(departments)],
				"status": "Active",
				"holiday_list": f"{company} 2026",
				"gcc_nationality": nationality,
				"gcc_contract_type": "Unlimited" if i % 2 else "Limited / Fixed Term",
				"gcc_contract_end_date": add_days(today(), 200 + 30 * i) if not i % 2 else None,
				"gcc_residence_id": f"{784 if country == 'United Arab Emirates' else 2}{19800000000 + i * 7919 + len(country)}",
				"gcc_wps_person_id": f"{10000000000000 + i * 1234567 + len(country):014d}",
				"gcc_visa_id": f"V{cfg['abbr']}{1000 + i}",
				"gcc_social_insurance_no": f"SI-{cfg['abbr']}-{5000 + i}" if nationality == country else None,
				"gcc_bank_routing_code": "803320101",
				"gcc_bank_short_name": cfg["wps"]["gcc_wps_bank_short_name"],
				"iban": make_iban(country, 7000000 + i * 1111 + len(country)),
			}
		).insert()
		employees.append(emp)
		log(f"  employee {emp.name} {first} {last} ({nationality})")
	return employees


def make_documents(country, cfg, employees):
	expiries = [-12, 18, 45, 400, 700, 25, 900]
	for i, emp in enumerate(employees):
		national = emp.gcc_nationality == country
		docs = [("Passport", emp.gcc_nationality, add_days(today(), 900 + 100 * i))]
		if national:
			# Emirates ID, QID, Civil ID and CPR are held by nationals too
			docs.append((cfg.get("national_doc") or cfg["residence_doc"], country, add_days(today(), expiries[i])))
		elif i != len(employees) - 1:
			# the last expatriate gets no residence document so "Missing Mandatory Documents" has data
			docs.append((cfg["residence_doc"], country, add_days(today(), expiries[i])))
		if not national:
			docs.append(("Work Permit", country, add_days(today(), expiries[(i + 2) % len(expiries)])))
			docs.append(("Residence Visa", country, add_days(today(), expiries[i])))
			for extra in cfg["extra_docs"]:
				docs.append((extra, country, add_days(today(), expiries[(i + 1) % len(expiries)])))
		docs.append(("Health Insurance Card", country, add_days(today(), expiries[(i + 3) % len(expiries)])))
		docs.append(("Employment Contract", country, emp.gcc_contract_end_date or add_days(today(), 730 + 30 * i)))
		for doc_type, issuing, expiry in docs:
			if frappe.db.exists("Employee Compliance Document", {"employee": emp.name, "document_type": doc_type}):
				continue
			frappe.get_doc(
				{
					"doctype": "Employee Compliance Document",
					"employee": emp.name,
					"document_type": doc_type,
					"document_number": f"{doc_type[:3].upper()}{abs(hash((emp.name, doc_type))) % 10**8:08d}",
					"issuing_country": issuing,
					"issue_date": add_days(add_months(expiry, -24), 0),
					"expiry_date": expiry,
				}
			).insert()


# --------------------------------------------------------------------------- payroll


def set_contract_flags(country, employees):
	"""Contracts registered with the ministry, except the second national in KSA (to show that
	Saudis without a documented Qiwa contract stop counting for Nitaqat)."""
	for i, emp in enumerate(employees):
		registered = 0 if (country == "Saudi Arabia" and i == 1) else 1
		frappe.db.set_value(
			"Employee",
			emp.name,
			{"gcc_contract_registered": registered, "gcc_contract_registered_on": emp.date_of_joining if registered else None,
			 "gcc_pay_basis": "Monthly"},
		)


def demo_base(index, cfg):
	low, high = cfg["salary"]
	return round(low + (high - low) * ((index * 37) % 100) / 100, -1 if high > 5000 else 0)


def set_component_accounts(company, cfg):
	"""GL accounts per component, needed for the Payroll Entry accrual journal."""
	abbr = cfg["abbr"]
	si_payable = f"Social Insurance Payable - {abbr}"
	if not frappe.db.exists("Account", si_payable):
		frappe.get_doc(
			{
				"doctype": "Account",
				"account_name": "Social Insurance Payable",
				"parent_account": f"Duties and Taxes - {abbr}",
				"company": company,
			}
		).insert()
	accounts = {name: f"Salary - {abbr}" for name, *_ in EARNINGS}
	for name, _abbr, ctype, _cat in OTHER_COMPONENTS:
		if ctype == "Earning":
			accounts[name] = f"Salary - {abbr}"
		elif name == "Salary Advance Deduction":
			accounts[name] = f"Employee Advances - {abbr}"
		else:
			accounts[name] = si_payable
	for component, account in accounts.items():
		doc = frappe.get_doc("Salary Component", component)
		if not any(row.company == company for row in doc.accounts):
			doc.append("accounts", {"company": company, "account": account})
			doc.save()


def assign_structure(company, cfg, employees, structure):
	"""Assign the full structure; from September for employees already on the old one."""
	for i, emp in enumerate(employees):
		if frappe.db.exists(
			"Salary Structure Assignment", {"employee": emp.name, "salary_structure": structure, "docstatus": 1}
		):
			continue
		previous = frappe.db.get_value(
			"Salary Structure Assignment", {"employee": emp.name, "docstatus": 1}, "base", order_by="from_date desc"
		)
		from_date = getdate("2026-09-01") if previous else getdate("2026-01-01")
		frappe.get_doc(
			{
				"doctype": "Salary Structure Assignment",
				"employee": emp.name,
				"salary_structure": structure,
				"company": company,
				"currency": cfg["currency"],
				"from_date": max(getdate(emp.date_of_joining), from_date),
				"base": previous or demo_base(i, cfg),
			}
		).insert().submit()


def reset_standalone_payroll(company):
	"""Remove salary slips created without a Payroll Entry (older demo runs) and what depends on them."""
	slips = frappe.get_all(
		"Salary Slip",
		filters={"company": company, "payroll_entry": ("is", "not set"), "docstatus": ("!=", 2)},
		pluck="name",
	)
	if not slips:
		return
	for name in frappe.get_all("WPS Payroll File", {"company": company}, pluck="name"):
		frappe.delete_doc("WPS Payroll File", name, force=True)
	for name in frappe.get_all("GCC Gratuity Calculation", {"company": company}, pluck="name"):
		cancel_and_delete("GCC Gratuity Calculation", name)
	for name in frappe.get_all("Salary Slip", {"company": company, "payroll_entry": ("is", "not set")}, pluck="name"):
		cancel_and_delete("Salary Slip", name)
	for name in frappe.get_all("Additional Salary", {"company": company}, pluck="name"):
		cancel_and_delete("Additional Salary", name)
	log(f"  removed {len(slips)} standalone salary slips")


def cancel_and_delete(doctype, name):
	doc = frappe.get_doc(doctype, name)
	if doc.docstatus == 1:
		doc.cancel()
	frappe.delete_doc(doctype, name, force=True)


def additional_salary(emp, company, cfg, component, amount, payroll_date=None, from_date=None, to_date=None):
	filters = {"employee": emp.name, "salary_component": component, "docstatus": 1}
	if frappe.db.exists("Additional Salary", filters):
		return
	frappe.get_doc(
		{
			"doctype": "Additional Salary",
			"employee": emp.name,
			"company": company,
			"salary_component": component,
			"amount": amount,
			"currency": cfg["currency"],
			"payroll_date": payroll_date,
			"is_recurring": 1 if from_date else 0,
			"from_date": from_date,
			"to_date": to_date,
		}
	).insert().submit()


def make_payroll(company, cfg, employees):
	# one week of unpaid leave in October for the second expatriate
	lwp_emp = employees[4]
	if not frappe.db.exists("Leave Application", {"employee": lwp_emp.name, "leave_type": "Leave Without Pay"}):
		frappe.db.savepoint("demo_lwp")
		try:
			frappe.get_doc(
				{
					"doctype": "Leave Application",
					"employee": lwp_emp.name,
					"company": company,
					"leave_type": "Leave Without Pay",
					"from_date": "2026-10-12",
					"to_date": "2026-10-15",
					"posting_date": "2026-10-01",
					"status": "Approved",
					"leave_approver": "Administrator",
				}
			).insert().submit()
		except Exception as e:
			frappe.db.rollback(save_point="demo_lwp")
			log(f"  leave without pay skipped: {e}")

	unit = cfg["salary"][0]
	for emp in employees[3:5]:
		additional_salary(emp, company, cfg, "Overtime", round(unit * 0.08, 2), payroll_date="2026-11-25")
	additional_salary(employees[1], company, cfg, "Performance Bonus", round(unit * 0.5, 2), payroll_date="2026-10-20")
	additional_salary(
		employees[5], company, cfg, "Salary Advance Deduction", round(unit * 0.1, 2),
		from_date="2026-09-01", to_date="2026-11-30",
	)

	cost_center = frappe.get_cached_value("Company", company, "cost_center")
	payable = frappe.get_cached_value("Company", company, "default_payroll_payable_account")
	for month in MONTHS:
		start, end = getdate(month), get_last_day(month)
		if frappe.db.exists("Payroll Entry", {"company": company, "start_date": start, "docstatus": 1}):
			continue
		pe = frappe.get_doc(
			{
				"doctype": "Payroll Entry",
				"company": company,
				"posting_date": end,
				"payroll_frequency": "Monthly",
				"start_date": start,
				"end_date": end,
				"currency": cfg["currency"],
				"exchange_rate": 1,
				"payroll_payable_account": payable,
				"cost_center": cost_center,
				"validate_attendance": 0,
				"salary_slip_based_on_timesheet": 0,
			}
		)
		pe.fill_employee_details()
		pe.insert()
		pe.submit()  # creates the salary slips
		pe.reload()
		pe.submit_salary_slips()  # submits them and books the accrual journal entry
		jv = frappe.db.get_value("Salary Slip", {"payroll_entry": pe.name}, "journal_entry")
		log(f"  payroll entry {pe.name} {month[:7]}: {len(pe.employees)} slips, journal {jv}")


def make_gratuity(company, employees, country):
	cases = [
		(employees[0], "Termination by Employer"),  # national: shows who the rule covers
		(employees[2], "Resignation"),
		(employees[3], "End of Fixed-Term Contract"),  # under 1 year
		(employees[4], "Resignation"),  # expatriate, 4.6 years
		(employees[6], "Termination by Employer"),  # expatriate, 15.2 years: later slabs and caps
	]
	for emp, reason in cases:
		if frappe.db.exists("GCC Gratuity Calculation", {"employee": emp.name, "docstatus": ("!=", 2)}):
			continue
		doc = frappe.get_doc(
			{
				"doctype": "GCC Gratuity Calculation",
				"employee": emp.name,
				"company": company,
				"posting_date": "2026-11-30",
				"relieving_date": "2026-11-30",
				"separation_reason": reason,
				"wage_source": "Last Salary Slip",
			}
		).insert()
		if doc.gratuity_amount:
			doc.submit()
		log(f"  gratuity {emp.employee_name}: {reason} -> {doc.gratuity_amount} ({doc.calculation_note or 'ok'})")


def make_wps_files(company):
	"""A WPS file per payroll month; Sep and Oct marked submitted (Oct late for Kuwait), Nov pending."""
	from gcc_hr_compliance.compliance.utils import get_country_rule_for_company
	from gcc_hr_compliance.compliance.wps_tracking import wps_due_date

	rule = get_country_rule_for_company(company)
	for month in MONTHS:
		start, end = getdate(month), get_last_day(month)
		if frappe.db.exists("WPS Payroll File", {"company": company, "from_date": start}):
			continue
		doc = frappe.get_doc(
			{
				"doctype": "WPS Payroll File",
				"company": company,
				"from_date": start,
				"to_date": end,
				"payment_date": end,
				"employer_reference": end.strftime("%b%Y").upper(),
				"payroll_entry": frappe.db.get_value(
					"Payroll Entry", {"company": company, "start_date": start, "docstatus": 1}
				),
			}
		).insert()
		doc.get_salary_slips()
		try:
			doc.generate_file()
		except frappe.ValidationError:
			frappe.clear_last_message()
			log(f"  WPS file {doc.name} has validation messages:\n    {doc.validation_messages}")
			continue
		due = wps_due_date(end, rule.wps_due_days) if rule else None
		if month != MONTHS[-1]:
			late = 3 if (company == "GCC Demo Kuwait WLL" and month == MONTHS[1]) else 0
			submitted = add_days(due or end, late)
			if getdate(submitted) <= getdate(today()):
				doc.submitted_on = submitted
				doc.save()
		log(f"  WPS file {doc.name} {month[:7]}: {doc.file_name} [{doc.submission_status}]")


APPRAISAL_SCORES = [4.7, 3.8, 2.9, 1.7, 4.1, 0.9, 3.2]


def make_appraisals(company, cfg, employees):
	"""2026 annual review with manually rated goals, so the Omani Increment Planner has scores."""
	if not frappe.db.exists("KRA", "Job Performance"):
		frappe.get_doc({"doctype": "KRA", "title": "Job Performance"}).insert()
	template = "GCC Demo Annual Review"
	if not frappe.db.exists("Appraisal Template", template):
		frappe.get_doc(
			{
				"doctype": "Appraisal Template",
				"template_title": template,
				"goals": [{"key_result_area": "Job Performance", "per_weightage": 100}],
			}
		).insert()
	cycle_name = f"{cfg['abbr']} Annual Review 2026"
	cycle = frappe.db.get_value("Appraisal Cycle", {"cycle_name": cycle_name})
	if not cycle:
		cycle = frappe.get_doc(
			{
				"doctype": "Appraisal Cycle",
				"cycle_name": cycle_name,
				"company": company,
				"start_date": "2026-01-01",
				"end_date": "2026-12-31",
				"kra_evaluation_method": "Manual Rating",
				"calculate_final_score_based_on_formula": 1,
				"final_score_formula": "goal_score",
				"status": "In Progress",
			}
		).insert().name
	for i, emp in enumerate(employees):
		if frappe.db.exists("Appraisal", {"employee": emp.name, "appraisal_cycle": cycle, "docstatus": 1}):
			continue
		appraisal = frappe.get_doc(
			{
				"doctype": "Appraisal",
				"employee": emp.name,
				"company": company,
				"appraisal_cycle": cycle,
				"appraisal_template": template,
				"rate_goals_manually": 1,
				"goals": [{"kra": "Job Performance", "per_weightage": 100, "score": APPRAISAL_SCORES[i % len(APPRAISAL_SCORES)]}],
			}
		).insert()
		appraisal.submit()
		log(f"  appraisal {appraisal.name} {emp.employee_name}: final score {appraisal.final_score}")



def make_benefits(country, cfg, company, employees):
	"""2026 annual leave (some taken in November), air tickets for expatriates, Ramadan 2027 dates."""
	frappe.db.set_single_value("GCC HR Settings", {"ramadan_start": "2027-02-08", "ramadan_end": "2027-03-09"})
	days = frappe.db.get_value("GCC Country Rule", country, "annual_leave_days") or 30
	for i, emp in enumerate(employees):
		if not frappe.db.exists("Leave Allocation", {"employee": emp.name, "leave_type": "Annual Leave", "docstatus": 1}):
			frappe.get_doc(
				{
					"doctype": "Leave Allocation",
					"employee": emp.name,
					"leave_type": "Annual Leave",
					"from_date": "2026-01-01",
					"to_date": "2026-12-31",
					"new_leaves_allocated": days,
				}
			).insert().submit()
		if i % 3 == 0 and not frappe.db.exists("Leave Application", {"employee": emp.name, "leave_type": "Annual Leave"}):
			frappe.db.savepoint("demo_annual_leave")
			try:
				frappe.get_doc(
					{
						"doctype": "Leave Application",
						"employee": emp.name,
						"company": company,
						"leave_type": "Annual Leave",
						"from_date": "2026-11-09",
						"to_date": "2026-11-12",
						"posting_date": "2026-11-01",
						"status": "Approved",
						"leave_approver": "Administrator",
					}
				).insert().submit()
			except Exception as e:
				frappe.db.rollback(save_point="demo_annual_leave")
				log(f"  annual leave skipped: {e}")
		if emp.gcc_nationality_category == "Expatriates" and not emp.gcc_air_ticket_every_months:
			emp.db_set(
				{
					"gcc_air_ticket_every_months": 24 if i % 2 else 12,
					"gcc_air_ticket_value": round(cfg["salary"][0] * 0.4, -1 if cfg["salary"][0] > 5000 else 0),
					"gcc_air_ticket_destination": emp.gcc_nationality,
					"gcc_air_ticket_last_date": add_days(getdate("2026-11-30"), -200 * (i % 3 + 1)),
				}
			)
	log("  leave allocations and air tickets")


INSURANCE_CLASS = {"Saudi Arabia": "CCHI Class B", "United Arab Emirates": "Enhanced Benefits Plan", "Qatar": "Basic"}
COUNTRY_CODES = {"United Arab Emirates": "AE", "Saudi Arabia": "SA", "Qatar": "QA", "Kuwait": "KW", "Bahrain": "BH", "Oman": "OM"}


def make_lifecycle(country, cfg, company, employees):
	"""Sick leave allocations, 2027 holiday list, insurance premiums, disciplinary cases and (UAE) attendance."""
	frappe.db.set_single_value("GCC HR Settings", "discipline_fine_component", "Disciplinary Fine")
	rule = frappe.get_doc("GCC Country Rule", country)
	paid_sick = [r for r in rule.statutory_leaves if r.leave_type_name.startswith("Sick Leave") and not r.is_lwp]
	for emp in employees:
		for tier in paid_sick:
			if frappe.db.exists("Leave Type", tier.leave_type_name) and not frappe.db.exists(
				"Leave Allocation", {"employee": emp.name, "leave_type": tier.leave_type_name, "docstatus": 1}
			):
				frappe.get_doc(
					{"doctype": "Leave Allocation", "employee": emp.name, "leave_type": tier.leave_type_name,
					 "from_date": "2026-01-01", "to_date": "2026-12-31", "new_leaves_allocated": tier.annual_allocation}
				).insert().submit()

	name = f"{company} 2027"
	if not frappe.db.exists("Holiday List", name):
		hl = frappe.get_doc({"doctype": "Holiday List", "holiday_list_name": name, "from_date": "2027-01-01",
							 "to_date": "2027-12-31", "country": COUNTRY_CODES[country]})
		hl.get_local_holidays()
		for day in cfg["weekend"]:
			hl.weekly_off = day
			hl.get_weekly_off_dates()
		hl.insert()

	premium = round(cfg["salary"][0] * 1.5, -1 if cfg["salary"][0] > 5000 else 0)
	frappe.db.sql(
		"""update `tabEmployee Compliance Document` set annual_cost = %s, insurance_class = %s,
			dependants_covered = (case when right(employee, 1) in ('1', '4', '7') then 2 else 0 end)
		where company = %s and document_type = 'Health Insurance Card' and ifnull(annual_cost, 0) = 0""",
		(premium, INSURANCE_CLASS.get(country, "Standard"), company),
	)

	if not frappe.db.exists("GCC Disciplinary Action", {"company": company}):
		frappe.get_doc(
			{"doctype": "GCC Disciplinary Action", "employee": employees[1].name, "violation": "Repeated late arrival",
			 "violation_date": add_days(today(), -6), "discovered_on": add_days(today(), -5)}
		).insert()
		if country == "United Arab Emirates":
			frappe.get_doc(
				{"doctype": "GCC Disciplinary Action", "employee": employees[2].name, "violation": "Unauthorised absence",
				 "violation_date": "2026-11-01", "discovered_on": "2026-11-02", "charged_on": "2026-11-04",
				 "investigation_completed_on": "2026-11-08", "employee_defence": "Family emergency, no notice given",
				 "penalty": "Fine", "fine_days": 2, "penalty_date": "2026-11-10", "notified_on": "2026-11-10"}
			).insert().submit()

	if country == "United Arab Emirates":
		make_attendance(employees)
	log("  sick leave, 2027 holidays, insurance costs, discipline")


def make_attendance(employees):
	"""Two weeks of attendance (16-29 Nov 2026): 8 h days, one employee with long days and no rest day."""
	if frappe.db.exists("Attendance", {"employee": employees[0].name, "attendance_date": "2026-11-16"}):
		return
	for i, emp in enumerate(employees[:4]):
		for n in range(14):
			day = add_days(getdate("2026-11-16"), n)
			long_hours = i == 3
			if not long_hours and day.weekday() in (5, 6):
				continue
			frappe.get_doc(
				{"doctype": "Attendance", "employee": emp.name, "attendance_date": day, "status": "Present",
				 "working_hours": 11 if long_hours and n % 2 == 0 else 9 if long_hours else 8}
			).insert().submit()


def rebuild_demo_payroll():
	"""Re-run the demo payroll under the current GCC Country Rules.

	Removes the GCC Demo companies' WPS files, gratuity calculations and payroll runs
	(cancelling a Payroll Entry also removes its salary slips and accrual journals), then
	rebuilds them with create_demo_data(). Other companies are never touched.

		bench --site <site> execute gcc_hr_compliance.setup.demo.rebuild_demo_payroll
	"""
	frappe.flags.mute_emails = True
	for country, cfg in COMPANIES.items():
		company = cfg["company_name"]
		if not frappe.db.exists("Company", company):
			continue
		for name in frappe.get_all("WPS Payroll File", {"company": company}, pluck="name"):
			frappe.delete_doc("WPS Payroll File", name, force=True)
		for name in frappe.get_all("GCC Gratuity Calculation", {"company": company}, pluck="name"):
			cancel_and_delete("GCC Gratuity Calculation", name)
		for name in frappe.get_all("Payroll Entry", {"company": company, "docstatus": 1}, pluck="name", order_by="start_date desc"):
			frappe.get_doc("Payroll Entry", name).cancel()
		for name in frappe.get_all("Payroll Entry", {"company": company, "docstatus": 2}, pluck="name"):
			frappe.delete_doc("Payroll Entry", name, force=True)
		# Checkpoint after each company: this is a long `bench execute` script, not a web request;
		# keep prior companies' cleanup if a later one fails.
		frappe.db.commit()  # nosemgrep: frappe-manual-commit
		log(f"cleared payroll for {company}")
	create_demo_data()


def setup_demo_site(company="Matiyas Solutions LLC", abbr="MSL", country="Oman", currency="OMR",
					timezone="Asia/Muscat", admin_email="hr.admin@example.com", admin_password=None):
	"""Fresh site in one step: finish the setup wizard, then load the demo data for all six
	GCC countries. Safe to re-run. The setup wizard creates an HR admin user; pass
	admin_password to choose it, otherwise one is generated and printed.

		bench --site <site> execute gcc_hr_compliance.setup.demo.setup_demo_site \
			--kwargs "{'admin_password': '...'}"
	"""
	from frappe.desk.page.setup_wizard.setup_wizard import setup_complete

	frappe.flags.mute_emails = True
	if not frappe.is_setup_complete():
		admin_password = admin_password or frappe.generate_hash(length=12)
		year = getdate(today()).year
		setup_complete(
			{
				"language": "English",
				"country": country,
				"timezone": timezone,
				"currency": currency,
				"full_name": "GCC HR Admin",
				"email": admin_email,
				"password": admin_password,
				"company_name": company,
				"company_abbr": abbr,
				"chart_of_accounts": "Standard",
				"fy_start_date": f"{year}-01-01",
				"fy_end_date": f"{year}-12-31",
				"setup_demo": 0,
			}
		)
		# Persist the setup wizard's work before the separate, long create_demo_data() run below;
		# this is a `bench execute` script, not a web request.
		frappe.db.commit()  # nosemgrep: frappe-manual-commit
		log(f"setup wizard complete: {company} ({country}); HR admin login {admin_email} / {admin_password}")
	create_demo_data()


# December overtime in hours (hours, type, days worked) for the Overtime Compliance report;
# the fourth expatriate exceeds the daily limit on purpose
OVERTIME_HOURS = [(6, "Normal", 4), (3, "Night", 2), (9, "Normal", 3)]


def make_overtime_hours(country, company, employees):
	frappe.flags.mute_messages = True
	try:
		for emp, (hours, ot_type, days) in zip(employees[3:6], OVERTIME_HOURS):
			if frappe.db.exists("Additional Salary", {"employee": emp.name, "gcc_overtime_hours": (">", 0), "docstatus": 1}):
				continue
			doc = frappe.get_doc(
				{
					"doctype": "Additional Salary",
					"employee": emp.name,
					"company": company,
					"salary_component": "Overtime",
					"amount": 0,
					"currency": frappe.get_cached_value("Company", company, "default_currency"),
					"payroll_date": "2026-12-10",
					"gcc_overtime_hours": hours,
					"gcc_overtime_type": ot_type,
					"gcc_overtime_days": days,
				}
			).insert()
			doc.submit()
			log(f"  overtime {emp.employee_name}: {hours} h {ot_type.lower()} over {days} day(s) -> {doc.amount}")
	finally:
		frappe.flags.mute_messages = False

