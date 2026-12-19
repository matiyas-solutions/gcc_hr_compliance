-- Step 1 of moving a site from the old app `gulf_hr_compliance` to `gcc_hr_compliance`.
-- Run BEFORE anything else (the site cannot load the old app once it is removed):
--   bench --site <site> mariadb < apps/gcc_hr_compliance/gcc_hr_compliance/setup/migrate_from_gulf.sql
-- then flush the Redis cache and run step 2:
--   bench --site <site> execute gcc_hr_compliance.setup.migrate_from_gulf.run
--   bench --site <site> migrate

-- `bench mariadb` starts the client in safe-update mode
SET SQL_SAFE_UPDATES = 0;

UPDATE `tabInstalled Application` SET app_name = 'gcc_hr_compliance' WHERE app_name = 'gulf_hr_compliance';
UPDATE `tabDefaultValue` SET defvalue = REPLACE(defvalue, '"gulf_hr_compliance"', '"gcc_hr_compliance"')
	WHERE parent = '__global' AND defkey = 'installed_apps';

UPDATE `tabModule Def` SET name = 'GCC HR Compliance', module_name = 'GCC HR Compliance', app_name = 'gcc_hr_compliance'
	WHERE name = 'Gulf HR Compliance';
UPDATE `tabDocType` SET module = 'GCC HR Compliance' WHERE module = 'Gulf HR Compliance';
UPDATE `tabReport` SET module = 'GCC HR Compliance' WHERE module = 'Gulf HR Compliance';
UPDATE `tabWorkspace` SET module = 'GCC HR Compliance' WHERE module = 'Gulf HR Compliance';

-- patches already applied under the old package path must not run again
UPDATE `tabPatch Log` SET patch = REPLACE(patch, 'gulf_hr_compliance.', 'gcc_hr_compliance.')
	WHERE patch LIKE 'gulf_hr_compliance.%';
-- scheduler entries are recreated from the new hooks on migrate
DELETE FROM `tabScheduled Job Type` WHERE method LIKE 'gulf_hr_compliance.%';
