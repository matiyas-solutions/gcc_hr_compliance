# Copyright (c) 2026, Gulf HR Compliance contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import date_diff, flt, now_datetime

from gulf_hr_compliance.compliance import wps
from gulf_hr_compliance.compliance.utils import get_country_rule_for_company

HEADER_FIELDS = (
	"employer_id",
	"employer_bank_routing_code",
	"employer_bank_short_name",
	"employer_iban",
	"payer_id",
	"employer_reference",
	"from_date",
	"to_date",
	"currency",
)


class WPSPayrollFile(Document):
	def validate(self):
		if self.from_date and self.to_date and self.from_date > self.to_date:
			frappe.throw(_("From Date cannot be after To Date"))
		rule = get_country_rule_for_company(self.company)
		self.country = rule.name if rule else None
		if not self.wps_format:
			self.wps_format = (rule and rule.wps_format) or "Generic Bank CSV"
		if not self.currency:
			self.currency = (rule and rule.currency) or frappe.get_cached_value(
				"Company", self.company, "default_currency"
			)
		self.total_employees = len(self.employees)
		self.total_net_pay = sum(flt(r.net_pay) for r in self.employees)

	@frappe.whitelist()
	def get_salary_slips(self):
		filters = {"company": self.company, "docstatus": 1}
		if self.payroll_entry:
			filters["payroll_entry"] = self.payroll_entry
		else:
			filters.update({"start_date": (">=", self.from_date), "end_date": ("<=", self.to_date)})
		slips = frappe.get_all("Salary Slip", filters=filters, pluck="name", order_by="employee")
		if not slips:
			frappe.throw(_("No submitted Salary Slips found for the selected period"))

		self.set("employees", [])
		for name in slips:
			self.append("employees", build_row(frappe.get_doc("Salary Slip", name)))
		self.save()
		return len(slips)

	@frappe.whitelist()
	def generate_file(self):
		if not self.employees:
			frappe.throw(_("Fetch salary slips first"))
		header = {f: self.get(f) for f in HEADER_FIELDS}
		rows = [r.as_dict() for r in self.employees]

		errors = wps.validate(self.wps_format, header, rows)
		self.validation_messages = "\n".join(errors)
		if errors:
			self.save()
			frappe.throw(
				"<br>".join(frappe.utils.escape_html(e) for e in errors[:50]),
				title=_("Fix these before generating the {0} file").format(self.wps_format),
			)

		now = now_datetime()
		file_name, content = wps.generate(self.wps_format, header, rows, now)
		file_doc = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": file_name,
				"attached_to_doctype": self.doctype,
				"attached_to_name": self.name,
				"attached_to_field": "generated_file",
				"is_private": 1,
				"content": content.encode("utf-8"),
			}
		).insert()
		self.file_name = file_name
		self.generated_file = file_doc.file_url
		self.generated_on = now
		self.save()
		return file_doc.file_url


def build_row(slip) -> dict:
	categories = {}
	for row in slip.earnings:
		if row.salary_component not in categories:
			categories[row.salary_component] = (
				frappe.get_cached_value("Salary Component", row.salary_component, "gulf_wps_category") or "Other Fixed"
			)
	totals = {"Basic": 0.0, "Housing": 0.0, "Other Fixed": 0.0, "Variable": 0.0}
	for row in slip.earnings:
		if not row.do_not_include_in_total:
			totals[categories[row.salary_component]] += flt(row.amount)

	net = flt(slip.net_pay if slip.is_rounding_total_disabled() else slip.rounded_total)
	variable = min(totals["Variable"], max(net, 0))
	emp = frappe.get_cached_value(
		"Employee",
		slip.employee,
		["gulf_wps_person_id", "gulf_residence_id", "gulf_visa_id", "gulf_bank_routing_code",
		 "gulf_bank_short_name", "iban", "bank_ac_no", "bank_name"],
		as_dict=True,
	)
	return {
		"employee": slip.employee,
		"employee_name": slip.employee_name,
		"salary_slip": slip.name,
		"person_id": emp.gulf_wps_person_id,
		"residence_id": emp.gulf_residence_id,
		"visa_id": emp.gulf_visa_id,
		"bank_routing_code": emp.gulf_bank_routing_code,
		"bank_short_name": emp.gulf_bank_short_name or emp.bank_name,
		"iban": emp.iban or emp.bank_ac_no,
		"start_date": slip.start_date,
		"end_date": slip.end_date,
		"days_in_period": date_diff(slip.end_date, slip.start_date) + 1,
		"payment_days": flt(slip.payment_days),
		"leave_days": max(flt(slip.total_working_days) - flt(slip.payment_days), 0),
		"basic_salary": totals["Basic"],
		"housing_allowance": totals["Housing"],
		"other_fixed": totals["Other Fixed"],
		"variable_income": variable,
		"deductions": flt(slip.total_deduction) + flt(slip.get("total_loan_repayment")),
		"social_security_deduction": flt(slip.get("gulf_si_employee_contribution")),
		"fixed_income": max(net - variable, 0),
		"net_pay": net,
		"currency": slip.currency,
	}
