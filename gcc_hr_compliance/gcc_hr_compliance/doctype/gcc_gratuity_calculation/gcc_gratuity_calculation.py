# Copyright (c) 2026, Matiyas Solutions LLP
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, date_diff, flt, getdate

from gcc_hr_compliance.compliance.gratuity import compute_for_employee
from gcc_hr_compliance.compliance.separation import separation_terms
from gcc_hr_compliance.compliance.utils import get_country_rule_for_company


class GCCGratuityCalculation(Document):
	def validate(self):
		if not self.date_of_joining:
			self.date_of_joining = frappe.db.get_value("Employee", self.employee, "date_of_joining")
		if getdate(self.relieving_date) < getdate(self.date_of_joining):
			frappe.throw(_("Last Working Day cannot be before Date of Joining"))
		self.calculate()

	def calculate(self):
		rule = get_country_rule_for_company(self.company)
		if not rule:
			frappe.throw(
				_("No enabled GCC Country Rule for the country of Company {0}").format(frappe.bold(self.company))
			)
		if not rule.gratuity_slabs:
			frappe.throw(_("GCC Country Rule {0} has no gratuity slabs").format(frappe.bold(rule.name)))
		if self.wage_source == "Last Salary Slip" and not rule.gratuity_base_components:
			frappe.throw(
				_("Set the Base Wage Components in GCC Country Rule {0}, or switch Wage Source to Manual").format(
					frappe.bold(rule.name)
				)
			)

		self.country = rule.name
		self.currency = rule.currency or frappe.get_cached_value("Company", self.company, "default_currency")

		terms = separation_terms(
			rule.as_dict(),
			self.separation_reason,
			date_diff(self.relieving_date, self.date_of_joining) / 365.0,
			frappe.db.get_value("Employee", self.employee, "gcc_pay_basis") or "Monthly",
		)
		self.notice_required_days = terms["notice_days"]
		self.final_settlement_due_date = (
			add_days(self.relieving_date, terms["settlement_days"]) if terms["settlement_days"] else None
		)

		refetch_leave = self.is_new() or self.has_value_changed("employee") or self.has_value_changed("relieving_date")
		data = compute_for_employee(
			self.employee,
			self.relieving_date,
			terms["gratuity_reason"],
			rule_doc=rule,
			monthly_wage=flt(self.base_monthly_wage) if self.wage_source == "Manual" else None,
			unpaid_leave_days=None if refetch_leave else flt(self.unpaid_leave_days),
		)
		if not data:
			frappe.throw(_("Employee {0} has no Date of Joining").format(self.employee))

		res = data["result"]
		if self.wage_source == "Last Salary Slip":
			if not data["salary_slip"]:
				frappe.throw(_("No submitted Salary Slip found for {0}; use Manual wage source").format(self.employee))
			self.salary_slip = data["salary_slip"]
			self.base_monthly_wage = data["monthly_wage"]
		else:
			self.salary_slip = None

		self.total_service_days = data["total_service_days"]
		self.unpaid_leave_days = data["unpaid_leave_days"]
		self.eligible_service_days = data["eligible_service_days"]
		self.eligible_service_years = res.service_years
		self.daily_wage = res.daily_wage
		self.set("details", [dict(d, currency=self.currency) for d in res.details])
		self.gross_gratuity = res.gross
		self.cap_amount = res.cap
		self.entitlement_factor = res.factor
		self.gratuity_amount = res.amount
		self.calculation_note = res.note

	def on_cancel(self):
		if self.additional_salary and frappe.db.get_value("Additional Salary", self.additional_salary, "docstatus") == 1:
			frappe.throw(_("Cancel Additional Salary {0} first").format(frappe.bold(self.additional_salary)))

	@frappe.whitelist()
	def create_additional_salary(self):
		if self.docstatus != 1:
			frappe.throw(_("Submit the calculation first"))
		if self.additional_salary:
			return self.additional_salary
		if not flt(self.gratuity_amount):
			frappe.throw(_("Gratuity payable is zero"))
		component = frappe.db.get_single_value("GCC HR Settings", "gratuity_salary_component")
		if not component:
			frappe.throw(_("Set the Gratuity Earning Component in GCC HR Settings"))

		doc = frappe.get_doc(
			{
				"doctype": "Additional Salary",
				"employee": self.employee,
				"company": self.company,
				"salary_component": component,
				"amount": self.gratuity_amount,
				"currency": self.currency,
				"payroll_date": self.relieving_date,
				"overwrite_salary_structure_amount": 1,
				"ref_doctype": self.doctype,
				"ref_docname": self.name,
			}
		).insert()
		self.db_set("additional_salary", doc.name)
		return doc.name

	@frappe.whitelist()
	def create_full_and_final(self):
		"""Full and Final Statement with HRMS's outstanding items plus the gratuity, unused leave and
		air ticket from this app. Sets the Employee's relieving date from this calculation if empty."""
		frappe.only_for(("HR Manager", "System Manager"))
		if self.docstatus != 1:
			frappe.throw(_("Submit the calculation first"))
		existing = frappe.db.get_value("Full and Final Statement", {"employee": self.employee, "docstatus": ("<", 2)})
		if existing:
			return existing
		if not frappe.db.get_value("Employee", self.employee, "relieving_date"):
			frappe.db.set_value("Employee", self.employee, "relieving_date", self.relieving_date)
		ff = frappe.get_doc(
			{
				"doctype": "Full and Final Statement",
				"employee": self.employee,
				"company": self.company,
				"transaction_date": frappe.utils.today(),
			}
		)
		ff.relieving_date = self.relieving_date
		ff.get_outstanding_statements()
		ff.insert()
		return ff.name
