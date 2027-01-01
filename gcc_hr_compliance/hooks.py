app_name = "gcc_hr_compliance"
app_title = "GCC HR Compliance"
app_publisher = "Matiyas Solutions LLP"
app_description = "HR compliance for GCC countries (UAE, KSA, Qatar, Kuwait, Bahrain, Oman) on Frappe HR"
app_email = "business@matiyas.com"
app_license = "mit"
required_apps = ["frappe/erpnext", "frappe/hrms"]

# v16 moved desk routes from /app to /desk; the same code base runs on both
try:
	from frappe import __version__ as _frappe_version

	_desk = "/desk" if int(_frappe_version.split(".")[0]) >= 16 else "/app"
except Exception:
	_desk = "/app"

app_logo_url = "/assets/gcc_hr_compliance/images/gcc-hr-compliance-logo.svg"
app_home = f"{_desk}/gcc-hr-compliance"

add_to_apps_screen = [
	{
		"name": "gcc_hr_compliance",
		"logo": app_logo_url,
		"title": "GCC HR Compliance",
		"route": app_home,
		"has_permission": "gcc_hr_compliance.compliance.utils.check_app_permission",
	}
]

jinja = {"methods": ["gcc_hr_compliance.compliance.utils.arabic_amount_in_words"]}

# Installation
# ------------

after_install = "gcc_hr_compliance.install.after_install"
after_migrate = "gcc_hr_compliance.install.after_migrate"
before_uninstall = "gcc_hr_compliance.install.before_uninstall"

# Desk
# ----

doctype_js = {
	"Payroll Entry": "public/js/payroll_entry.js",
	"Leave Application": "public/js/leave_application.js",
	"Company": "public/js/company.js",
}

override_doctype_dashboards = {
	"Employee": "gcc_hr_compliance.compliance.dashboard.get_employee_dashboard",
}

# Document Events
# ---------------

doc_events = {
	"Company": {
		"on_update": "gcc_hr_compliance.install.on_company_update",
	},
	"Employee": {
		"validate": "gcc_hr_compliance.compliance.utils.set_employee_nationality_category",
	},
	"Additional Salary": {
		"validate": "gcc_hr_compliance.compliance.overtime.apply_overtime_hours",
	},
	# HRMS 16 only (the DocType does not exist on 15, so this never fires there)
	"Overtime Slip": {
		"validate": "gcc_hr_compliance.compliance.overtime.validate_overtime_slip",
	},
	"Holiday List": {
		"validate": "gcc_hr_compliance.compliance.holidays.warn_estimated_holidays",
	},
	"Full and Final Statement": {
		"before_insert": "gcc_hr_compliance.compliance.benefits.add_settlement_rows",
	},
	"Salary Slip": {
		"validate": [
			"gcc_hr_compliance.compliance.social_insurance.apply_social_insurance",
			"gcc_hr_compliance.compliance.payroll_checks.validate_salary_slip",
		],
	},
}

# Scheduled Tasks
# ---------------

scheduler_events = {
	"daily": [
		"gcc_hr_compliance.compliance.documents.process_document_expiry",
		"gcc_hr_compliance.compliance.wps_tracking.send_wps_deadline_alerts",
	],
}

# Testing
# -------

# before_tests = "gcc_hr_compliance.install.before_tests"
