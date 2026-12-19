"""Load the overtime defaults (wage basis, annual and total daily limits, notes) into
existing GCC Country Rules."""

from gcc_hr_compliance.install import update_country_rules


def execute():
	update_country_rules()
