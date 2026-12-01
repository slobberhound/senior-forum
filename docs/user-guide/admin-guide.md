# Senior Forum Admin Control Panel Guide

The Admin Control Panel provides administrators with tools to manage Senior Forum, its users, discussions, permissions, and website settings.

Only administrators can access the Admin Control Panel. Superadmins have additional privileges, including the ability to change other users' administrator levels.

![alt text](images/admin-options.png)

## Dashboard

The Dashboard provides an overview of the website's status and activity.

### System Checks

System checks identify potential configuration or maintenance issues with the website. Examples include:

- **Misago Version:** Checks whether the website is running an up-to-date version of Misago.
- **Forum Address:** Checks whether the website address is configured correctly for links in emails.
- **HTTPS:** Checks whether the website uses a secure HTTPS connection.

The Dashboard may display warnings when an issue needs attention.

### Analytics

The analytics section provides information about website activity, including:

- Threads started.
- Posts created.
- Attachments uploaded.
- User registrations.
- User deletions.
- Data download requests.

## Users

The Users section allows administrators to manage user accounts.

Administrators can:
- Create user accounts.
- Edit account information.
- Change user roles or permissions, depending on the site's permission settings.
- Suspend or delete accounts.
- View user account details and activity.

Superadmins can also change other users' administrator levels.

## Ranks

Ranks allow administrators to assign preset permissions to members.

The **Members** rank is the default rank. Administrators assign ranks to members manually. When a member is assigned a rank, they receive the permissions associated with that rank.

## Categories

The Categories section allows administrators to organize discussions.

Administrators can:
- Create categories.
- Edit existing categories.
- Delete categories.
- Reorder and organize categories.
- Configure permissions for individual categories.

## Permissions

The Permissions section controls what different user roles can access and do on Senior Forum.

![alt text](images/admin-permissions.png)

Administrators can configure permissions for different user groups, including guests, members, moderators, and administrators.

Permissions can be configured globally or separately for individual categories. Ranks can also provide members with preset permissions.

![alt text](images/admin-category-permissions.png)

## Attachments

The Attachments section allows administrators to view and manage files uploaded to Senior Forum.

Administrators can review and delete uploaded attachments.

## Themes

The Themes section allows administrators to customize the appearance of Senior Forum.

The frontend can be customized using CSS files that override the existing styles.

## Settings

The Settings section contains configuration options for different parts of Senior Forum.

Available settings include:

- **General:** General website configuration.
- **Users:** User account and registration settings.
- **Captcha:** CAPTCHA configuration.
- **Threads:** Discussion and thread settings.
- **Notifications:** Notification settings.
- **OAuth2:** OAuth2 authentication configuration.
- **Analytics:** Analytics settings.
- **Icons:** Website icon settings.
- **Legal Agreements:** User agreements and legal documents.
- **Attachment Types:** Manage supported attachment types.
- **Social Login:** Configure social login options.
- **Menu Items:** Manage website navigation menu items.

## Plugins

The Plugins section lists the plugins associated with Senior Forum.

<<<<<<< Updated upstream:docs/user-guide/admin-guide.md
Plugin functionality is implemented through the website's code rather than configured through this section.
=======
![alt text](images/admin-plugins.png)

Plugin functionality is implemented through the website's code rather than configured through this section.
>>>>>>> Stashed changes:docs/user-guide/admin-guide
