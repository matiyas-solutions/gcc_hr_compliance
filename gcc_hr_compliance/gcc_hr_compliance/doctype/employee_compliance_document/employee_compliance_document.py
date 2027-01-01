# Copyright (c) 2026, Matiyas Solutions LLP
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from gcc_hr_compliance.compliance.documents import gregorian_to_hijri, hijri_to_gregorian, update_status


class EmployeeComplianceDocument(Document):
	def validate(self):
		if self.issue_date and self.expiry_date and getdate(self.expiry_date) < getdate(self.issue_date):
			frappe.throw(_("Expiry Date cannot be before Issue Date"))
		if self.is_active and frappe.db.get_value("GCC Document Type", self.document_type, "has_expiry"):
			if not self.expiry_date:
				frappe.throw(_("Expiry Date is mandatory for {0}").format(self.document_type))
		self.sync_hijri()
		if self.has_value_changed("expiry_date"):
			self.last_reminder_on = None
		update_status(self)
		self.deactivate_superseded()

	def onload(self):
		# records saved before the Hijri field existed show it without a re-save
		if self.expiry_date and not self.expiry_date_hijri:
			self.expiry_date_hijri = "%04d-%02d-%02d" % gregorian_to_hijri(getdate(self.expiry_date))

	def sync_hijri(self):
		"""Gregorian date wins, except when only the Hijri date was edited (or no Gregorian date yet)."""
		hijri = (self.expiry_date_hijri or "").strip()
		before = self.get_doc_before_save()
		hijri_only = before and before.expiry_date_hijri != hijri and str(before.expiry_date or "") == str(self.expiry_date or "")
		if hijri and (not self.expiry_date or hijri_only):
			try:
				self.expiry_date = hijri_to_gregorian(*map(int, hijri.split("-")))
			except ValueError:
				frappe.throw(_("Expiry Date (Hijri) must look like 1448-03-15"))
		if self.expiry_date:
			self.expiry_date_hijri = "%04d-%02d-%02d" % gregorian_to_hijri(getdate(self.expiry_date))

	def deactivate_superseded(self):
		"""A renewed document replaces older active ones of the same type."""
		if not (self.is_active and self.expiry_date):
			return
		older = frappe.get_all(
			"Employee Compliance Document",
			filters={
				"employee": self.employee,
				"document_type": self.document_type,
				"is_active": 1,
				"name": ("!=", self.name or ""),
				"expiry_date": ("<", self.expiry_date),
			},
			pluck="name",
		)
		for name in older:
			frappe.db.set_value("Employee Compliance Document", name, {"is_active": 0, "status": "Inactive"})
		if older:
			frappe.msgprint(
				_("Marked {0} older {1} record(s) as inactive").format(len(older), self.document_type), alert=True
			)
