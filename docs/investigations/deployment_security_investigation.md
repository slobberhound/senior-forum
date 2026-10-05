# Deployment Security Investigation


## What Misago Includes
- Site admins may require users to confirm validity of their e-mail addresses via an activation link sent by email, or limit user account activation to administrator action. They can use custom Q&A challenge, ReCAPTCHA, Stop Forum Spam or IP's blacklist to combat spam registrations. Plethora of settings are available to control user account behavior, like username lengths or avatar restrictions
- Complete moderation toolset allowing admin-approved moderators to edit, move, hide, approve, delete or close user posted content. This also includes option to delete or block user accounts or avatars.
- Ban system allows you to ban existing users as well as forbid certain user names, e-mails or IP addresses from registering accounts.
- Permission system allowing you to control which features are available to users based on their rank, roles or category they are in.
- Posts edits log allowing you to see how user messages used to look in past as well as revert function protecting you from malignant users emptying their posts contents.
- Moderation queue for users and categories allowing you to moderate content before it becomes visible to other members of the community.

## Keeping user views secure

- ### For Normal Users
	- Use Misago's Role functionality to determine which roles (Guests, new members, trusted members, moderators, admins) can see, browse, post, or reply to specific threads or pages.
	- Control who can sign up, require email activation, admin approval, use captcha, and use bans for abusive accounts 
- ### For malicious actors
	- In other instances a user may be able to use a session ID to access pages or views they should not have access to. Misago uses Django which keeps session ID and user specific secrets in cookies.
	- To ensure these cookies are not stolen we must serve HTTPS only, with redirects for anyone attempting to use HTTP. We must also ensure cookies are set to "Secure", "HttpOnly", and with "SameSite=Lax" or stricter. We can ensure this by opening browser dev tools, going to application and then cookies and checking the flags.
	- Run Django's "manage.py check --deploy" inside the misago container to flag missing secure-cookie, HSTS, and SSL-redirect settings. Misago should set this itself.
	- Avoid using XSS in template overrides since this would sit outside Miasago's normal content sanitizing
## Secrets 
- Password reset and activation links do carry a token, we must confirm these links stop working after either one use or when the timer expires.
- For attachments and media URLs, if we choose to enable this we must ensure permisson checks are done that not anyone with the URL can download the media regardless of page permissions. Misago depends on long and hard to guess URLS and users not leaking them, and encourage users to not upload sensitive information via media. We must secure these URLS if we wish to keep them secure
-- For guessable thread and post IDs, the server checks permissions on every request using the role given so these IDs should b safe
- Make sure Nginx does not serve uploaded files directly as Django never gets to run its permission checks

## Admin Panel
- Admin panel at /admincp/ is public by default, the admin panel requires admin credentials in order to access fully but it may be a good idea to hide this entirely in production
- To disable /admincp/ from being available set MISAGO_ADMIN_PATH to an empty string. This disables the admin backend entirely. Might be a good idea to do this at all times unless changes are being made
- We could also restrict /admincp/ by IP using Nginx allow lines followed by a deny all.
- Misago makes users re-authenticate to reach admin areas and after a period of inactivity, this time limit can be controlled by MISAGO_ADMIN_SESSION_EXPIRATION
- Use unique passwords for admin accounts and do not post from the admin account

## Google Cloud
- Use 2-step verification on every google account with access
- Set a billing budget (rate limits for users) to reduce the effects of a compromise.
- The VM service account may carry broad permissions, so a service account with no permissions should be created to ensure the app cannot be tricked into making server side requests 
- ### Network and Firewall
	- Run "gcloud compute firewall-rules list" to view firewall rules
	- Public ports should only be set to port 80 and port 443
	- For SSH, either restrict port 22 for admin IPs:
		- `gcloud compute firewall-rules create allow-iap-ssh --allow=tcp:22 --source-ranges=35.235.240.0/20`
	- or use IAP to expose no public SSH at all:
		- `gcloud compute ssh misago-vm --zone=us-east1-b --tunnel-through-iap`
	- if SSH is enabled use fail2ban to ban fake login attempts
- ### OS
	- Turn on unattended-upgrades for the OS security patches and reboot regularly for kernel updates
	- Use shielded VM options, this enables Secure Boot, vTPM, and integrity monitering
	- Scheduled dish snapshots to save us if we need to rollback for any reason
	- Install Ops Agent to logs and metrics reach Cloud logging and monitering 
## Docker
- Only Nginx should be listening publicly, use "docker ps" and then "sudo ss -tlnp" to view 
- Rebuild periodically to receive dependency updates
- Use docker-compose.override.yaml instead of editing docker-compose.yaml directly 
- Ensure the Misago setup wizard correctly generates secure admin keys and Postgres credentials

## Email
- Use SMTP over TLS, and credentials are only stored in .env files
- Use SPF, DKIM, and DMARC on our domain so password-reset emails cannot be spoofed

## Custom code
- Ensure hardcoded secrets, raw SQL, or missing permission checks are not used.
- Use "pip-audit" for dependency requirements
- Enable GitHub dependabot and secret scanning
- Make sure no dev settings or dev compose files carry into production


## Logging
- Uptime check and alerts for CPU, disk, and budget
- If we use Sentry, turn off sending personal data
- For any incidents rotate SECRET_KEY, DB and SMTP credentials, and restore from backup as unattended-upgrades

## Backups
- use "./appctl" to backup and restore, copy the backups to a private cloud storage that has no public access. 
- ./appctl runs automatic daily backups with cron that get deleted after 10 days 
- Use the VM within google cloud to copy backups to a seperate private bucket in google cloud itself

## Moderation
- Misago has anti spam mitigations to validate IPs and emails, automatically rejecting certain registrations.
- Misago supports CAPTCHAs and IP blacklists to combat bots
- Misago includes a daily post limit option to restrict spam
- Misago moderation teams can view edit history of a post so a user cannot sneak in bad content after posting 
