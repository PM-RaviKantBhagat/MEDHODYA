-- Local development and CI only. Hosted databases get a generated password; see docs/DEPLOYMENT_GUIDE.md.
alter role medhodya_api with password 'local-development-only';
