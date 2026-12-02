"""Load the overtime defaults (wage basis, annual and total daily limits, notes) into
existing Gulf Country Rules."""

from gulf_hr_compliance.install import update_country_rules


def execute():
	update_country_rules()
