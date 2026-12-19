"""Public holidays: ERPNext's Holiday List already adds each country's holidays (Add Local Holidays,
from the `holidays` library). Islamic holidays come out as estimates, so remind HR to confirm them."""

ESTIMATED = ("estimated", "تقديري")


def is_estimated(description: str | None) -> bool:
	text = (description or "").lower()
	return any(word in text for word in ESTIMATED)


def warn_estimated_holidays(doc, method=None):
	"""Holiday List validate: list holidays still marked as estimated."""
	import frappe
	from frappe import _

	estimated = [h for h in doc.holidays if is_estimated(h.description)]
	if estimated:
		frappe.msgprint(
			_("These holidays are estimated. Confirm the dates once they are officially announced and update them:")
			+ "<br>"
			+ "<br>".join(f"{frappe.utils.formatdate(h.holiday_date)}: {frappe.utils.escape_html(h.description)}" for h in estimated[:20]),
			title=_("Estimated holidays"),
			indicator="orange",
		)
