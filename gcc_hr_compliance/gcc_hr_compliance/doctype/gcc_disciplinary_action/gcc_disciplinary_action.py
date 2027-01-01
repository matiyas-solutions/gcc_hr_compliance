# Copyright (c) 2026, Matiyas Solutions LLP
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, get_first_day, get_last_day, getdate

from gcc_hr_compliance.compliance.discipline import check_action
from gcc_hr_compliance.compliance.utils import get_country_rule_for_company


class GCCDisciplinaryAction(Document):
	def validate(self):
		rule = get_country_rule_for_company(self.company)
		d = lambda v: getdate(v) if v else None
		deadlines, problems = check_action(
			rule.as_dict() if rule else {},
			getdate(self.discovered_on),
			d(self.charged_on),
			d(self.investigation_completed_on),
			d(self.penalty_date),
			self.penalty or "",
			flt(self.fine_days),
			self.fines_this_month(),
		)
		self.charge_deadline = deadlines.get("charge_deadline")
		self.penalty_deadline = deadlines.get("penalty_deadline")
		self.compliance_notes = "\n".join(problems)
		self.status = "Cancelled" if self.docstatus == 2 else ("Penalty Decided" if self.penalty and self.penalty_date else "Open")
		if problems:
			frappe.msgprint("<br>".join(problems), title=_("Disciplinary time limits"), indicator="orange")

	def before_submit(self):
		if not (self.penalty and self.penalty_date):
			frappe.throw(_("Set the Penalty and the date it was decided before submitting"))
		if self.compliance_notes:
			frappe.throw(_("This penalty breaks the statutory rules:") + "<br>" + self.compliance_notes.replace("\n", "<br>"))

	def on_cancel(self):
		self.db_set("status", "Cancelled")

	def fines_this_month(self) -> float:
		if self.penalty != "Fine" or not self.penalty_date:
			return 0.0
		on = getdate(self.penalty_date)
		return flt(
			frappe.db.sql(
				"""select coalesce(sum(fine_days), 0) from `tabGCC Disciplinary Action`
				where employee = %s and docstatus = 1 and penalty = 'Fine' and name != %s
					and penalty_date between %s and %s""",
				(self.employee, self.name or "", get_first_day(on), get_last_day(on)),
			)[0][0]
		)

	@frappe.whitelist()
	def create_fine_deduction(self):
		"""Additional Salary deducting the fine (days' gross wage / 30) in the penalty's month."""
		from gcc_hr_compliance.compliance.overtime import monthly_wages

		frappe.only_for(("HR Manager", "System Manager"))
		if self.docstatus != 1 or self.penalty != "Fine" or self.additional_salary:
			frappe.throw(_("Only a submitted fine without a deduction can be deducted"))
		component = frappe.db.get_single_value("GCC HR Settings", "discipline_fine_component")
		if not component:
			frappe.throw(_("Set the Disciplinary Fine Component in GCC HR Settings"))
		_basic, gross = monthly_wages(self.employee, self.penalty_date)
		if not gross:
			frappe.throw(_("No salary slip found for {0} to value the fine").format(self.employee))
		add = frappe.get_doc(
			{
				"doctype": "Additional Salary",
				"employee": self.employee,
				"company": self.company,
				"salary_component": component,
				"payroll_date": self.penalty_date,
				"overwrite_salary_structure_amount": 1,
			}
		)
		add.amount = flt(gross / 30 * flt(self.fine_days), add.precision("amount"))
		add.insert()
		self.db_set("additional_salary", add.name)
		return add.name
