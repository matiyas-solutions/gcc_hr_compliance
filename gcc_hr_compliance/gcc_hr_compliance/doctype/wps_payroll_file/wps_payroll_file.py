# Copyright (c) 2026, Matiyas Solutions LLP
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import date_diff, flt, getdate, now_datetime, today

from gcc_hr_compliance.compliance import wps
from gcc_hr_compliance.compliance.utils import get_country_rule_for_company
from gcc_hr_compliance.compliance.wps_tracking import period_net_pay, wps_due_date, wps_status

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
		# always the payroll (company) currency: a new doc inherits the user's default currency otherwise
		self.currency = frappe.get_cached_value("Company", self.company, "default_currency")
		self.total_employees = len(self.employees)
		self.total_net_pay = sum(flt(r.net_pay) for r in self.employees)
		self.set_deadline_status(rule)

	def set_deadline_status(self, rule):
		if self.submitted_on and getdate(self.submitted_on) > getdate(today()):
			frappe.throw(_("Submitted On cannot be in the future"))
		self.due_date = wps_due_date(getdate(self.to_date), rule.wps_due_days) if rule else None
		self.submission_status = wps_status(
			getdate(self.due_date) if self.due_date else None,
			bool(self.generated_file),
			getdate(self.submitted_on) if self.submitted_on else None,
			getdate(today()),
		)
		period_total = period_net_pay(self.company, self.from_date, self.to_date)
		self.paid_percent = flt(self.total_net_pay * 100.0 / period_total, 2) if period_total else 0
		if rule and rule.wps_min_paid_percent and self.employees and self.paid_percent < rule.wps_min_paid_percent:
			frappe.msgprint(
				_("This file covers {0}% of the period's wages; {1} requires at least {2}% through WPS.").format(
					self.paid_percent, rule.name, rule.wps_min_paid_percent
				),
				indicator="orange",
				alert=True,
			)

	@frappe.whitelist()
	def get_salary_slips(self):
		filters = {"company": self.company, "docstatus": 1}
		if self.payroll_entry:
			filters["payroll_entry"] = self.payroll_entry
		else:
			filters.update({"start_date": (">=", self.from_date), "end_date": ("<=", self.to_date)})
		slips = frappe.get_all("Salary Slip", filters=filters, fields=["name", "employee"], order_by="employee")
		excluded = set(frappe.get_all("Employee", {"gcc_exclude_from_wps": 1}, pluck="name"))
		slips = [s.name for s in slips if s.employee not in excluded]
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
		header["include_evp"] = self.uae_include_evp
		header["company_name"] = self.company
		rule = get_country_rule_for_company(self.company)
		if rule:
			header["layout_columns"] = [c.as_dict() for c in rule.bank_layout_columns]
			header["layout_file_type"] = rule.bank_layout_file_type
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
		file_name, content = self.unique_file(header, rows, now)
		for old in frappe.get_all(
			"File", {"attached_to_doctype": self.doctype, "attached_to_name": self.name}, pluck="name"
		):
			frappe.delete_doc("File", old, ignore_permissions=True)
		file_doc = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": file_name,
				"attached_to_doctype": self.doctype,
				"attached_to_name": self.name,
				"attached_to_field": "generated_file",
				"is_private": 1,
				"content": content if isinstance(content, bytes) else content.encode("utf-8"),
			}
		).insert()
		self.file_name = file_name
		self.generated_file = file_doc.file_url
		self.generated_on = now
		self.save()
		return file_doc.file_url

	def unique_file(self, header: dict, rows: list[dict], now):
		"""Generate the file; formats that number same-day files (Oman SIF_<CR>_<bank>_<date>_001)
		get the next sequence not already used by another WPS file."""
		header["file_sequence"] = 1
		file_name, content = wps.generate(self.wps_format, header, rows, now)
		while header["file_sequence"] < 999 and frappe.db.exists(
			"File", {"file_name": file_name, "attached_to_name": ("!=", self.name)}
		):
			header["file_sequence"] += 1
			next_name, next_content = wps.generate(self.wps_format, header, rows, now)
			if next_name == file_name:  # this format has no sequence number
				break
			file_name, content = next_name, next_content
		return file_name, content


def build_row(slip) -> dict:
	def component(name, field):
		return frappe.get_cached_value("Salary Component", name, field)

	totals = {k: 0.0 for k in ("Basic", "Housing", "Transport", "Food", "Social Allowance", "Other Fixed", "Variable")}
	variable_types = dict.fromkeys(("Overtime", "Leave Encashment", "Housing", "Conveyance", "Medical", "Annual Passage", "Other"), 0.0)
	for row in slip.earnings:
		if row.do_not_include_in_total:
			continue
		category = component(row.salary_component, "gcc_wps_category") or "Other Fixed"
		totals[category] += flt(row.amount)
		if category == "Variable":
			variable_types[component(row.salary_component, "gcc_variable_pay_type") or "Other"] += flt(row.amount)

	reasons, deduction_names = [], []
	for row in slip.deductions:
		if flt(row.amount) and not row.do_not_include_in_total:
			deduction_names.append(row.salary_component)
			code = (component(row.salary_component, "gcc_deduction_reason") or "")[:2]
			if code:
				reasons.append(code)

	net = flt(slip.net_pay if slip.is_rounding_total_disabled() else slip.rounded_total)
	variable = min(totals["Variable"], max(net, 0))
	deductions = flt(slip.total_deduction) + flt(slip.get("total_loan_repayment"))
	notes = []
	if deductions:
		notes.append("Deductions: " + ", ".join(deduction_names or ["loan repayment"]))
	if not net:
		notes.append(f"No salary due: {flt(slip.payment_days):g} payment days")

	emp = frappe.get_cached_value(
		"Employee",
		slip.employee,
		["gcc_wps_person_id", "gcc_residence_id", "gcc_visa_id", "gcc_bank_routing_code",
		 "gcc_bank_short_name", "iban", "bank_ac_no", "bank_name"],
		as_dict=True,
	)
	return {
		"employee": slip.employee,
		"employee_name": slip.employee_name,
		"salary_slip": slip.name,
		"person_id": emp.gcc_wps_person_id,
		"residence_id": emp.gcc_residence_id,
		"visa_id": emp.gcc_visa_id,
		"bank_routing_code": emp.gcc_bank_routing_code,
		"bank_short_name": emp.gcc_bank_short_name or emp.bank_name,
		"iban": emp.iban or emp.bank_ac_no,
		"start_date": slip.start_date,
		"end_date": slip.end_date,
		"days_in_period": date_diff(slip.end_date, slip.start_date) + 1,
		"payment_days": flt(slip.payment_days),
		"leave_days": max(flt(slip.total_working_days) - flt(slip.payment_days), 0),
		"basic_salary": totals["Basic"],
		"housing_allowance": totals["Housing"],
		"transport_allowance": totals["Transport"],
		"food_allowance": totals["Food"],
		"social_allowance": totals["Social Allowance"],
		"other_fixed": totals["Other Fixed"] + totals["Transport"] + totals["Food"],
		"variable_income": variable,
		"overtime_pay": variable_types["Overtime"],
		"evp_housing": variable_types["Housing"],
		"evp_conveyance": variable_types["Conveyance"],
		"evp_medical": variable_types["Medical"],
		"evp_passage": variable_types["Annual Passage"],
		"leave_encashment": variable_types["Leave Encashment"],
		"deductions": deductions,
		"social_security_deduction": flt(slip.get("gcc_si_employee_contribution")),
		"deduction_reason_code": (reasons[0] if len(set(reasons)) == 1 and len(reasons) == len(deduction_names) else "99")
		if deductions
		else "",
		"notes": "; ".join(notes),
		"fixed_income": max(net - variable, 0),
		"net_pay": net,
		"currency": slip.currency,
	}
