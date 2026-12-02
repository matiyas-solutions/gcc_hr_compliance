app_name = "gulf_hr_compliance"
app_title = "Gulf HR Compliance"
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

app_logo_url = "/assets/gulf_hr_compliance/images/gulf-hr-compliance-logo.svg"
app_home = f"{_desk}/gulf-hr-compliance"

add_to_apps_screen = [
	{
		"name": "gulf_hr_compliance",
		"logo": app_logo_url,
		"title": "Gulf HR Compliance",
		"route": app_home,
		"has_permission": "gulf_hr_compliance.compliance.utils.check_app_permission",
	}
]

# Installation
# ------------

after_install = "gulf_hr_compliance.install.after_install"
after_migrate = "gulf_hr_compliance.install.after_migrate"
before_uninstall = "gulf_hr_compliance.install.before_uninstall"

# Desk
# ----

doctype_js = {
	"Payroll Entry": "public/js/payroll_entry.js",
}

override_doctype_dashboards = {
	"Employee": "gulf_hr_compliance.compliance.dashboard.get_employee_dashboard",
}

# Document Events
# ---------------

doc_events = {
	"Company": {
		"on_update": "gulf_hr_compliance.install.on_company_update",
	},
	"Employee": {
		"validate": "gulf_hr_compliance.compliance.utils.set_employee_nationality_category",
	},
	"Additional Salary": {
		"validate": "gulf_hr_compliance.compliance.overtime.apply_overtime_hours",
	},
	# HRMS 16 only (the DocType does not exist on 15, so this never fires there)
	"Overtime Slip": {
		"validate": "gulf_hr_compliance.compliance.overtime.validate_overtime_slip",
	},
	"Salary Slip": {
		"validate": [
			"gulf_hr_compliance.compliance.social_insurance.apply_social_insurance",
			"gulf_hr_compliance.compliance.payroll_checks.validate_salary_slip",
		],
	},
}

# Scheduled Tasks
# ---------------

scheduler_events = {
	"daily": [
		"gulf_hr_compliance.compliance.documents.process_document_expiry",
		"gulf_hr_compliance.compliance.wps_tracking.send_wps_deadline_alerts",
	],
}

# Testing
# -------

# before_tests = "gulf_hr_compliance.install.before_tests"
