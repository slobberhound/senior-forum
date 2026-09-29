# Investigation for Sentry Implementation

This document contains an investigation of the Sentry platform and what it can add to the Senior Forum project.

## What is Sentry?
Sentry is a developer-first application monitoring platform.
* It helps developers find and fix errors in their applications by capturing the following:
    - Errors
    - Logs
    - Traces
    - Session Replays
    - Profiles
    - Metrics
* Though the base version of Sentry is free, there is a pricing plan for larger projects and/or teams (see sources).
* AI-assisted debugging is also available through seer, to further help with fixing issues and root cause analysis.

## What can Sentry do for us?
Sentry can provide a web interface for Misago's logs. It automatically monitors and reports errors
* It allows developers to group and triage errors, identify the commits that may have introduced them, and trace requests across frontend and backend services.
* Sentry can send e-mails with notifications when users experience errors or edit their profile details (These are possible sources of forum spam).
* By implementing Sentry's Django integration, we can monitor the following:
    - Middleware stack
    - Signals
    - Database queries
    - Redis commands
    - Django cache access
* Regarding error handling, Sentry will automatically capture:
    - Unhandled exceptions and errors
    - Request data (HTTP method, URL, headers, form data)
    - User data (if send_default_pii=True is set and django.contrib.auth is used)
    - Logs as breadcrumbs

## How do we implement Sentry?
To use Sentry, an account must be created to connect Sentry to the forum project.
* Sentry will give us a DSN to connect our project with a dashboard on *sentry.io*.
* Then, we install the SDK in the Misago application and add the following to *settings.py*
```
import sentry_sdk

sentry_sdk.init(
    dsn="YOUR_DSN_HERE",
    send_default_pii=True,
    traces_sample_rate=1.0,
)
```
**Note:** *send_default_pii* determines if personal information, such as IP addresses and account information should be sent to Sentry.

## Summary
Sentry is essentially a way to simplify the error monitoring process. Setup seems simple to implement (assuming it isn't hard to install the SDK), but if we don't use it, we can simply trace the errors ourselves. Also, we would need permission from the stakeholder to implement it, since there is an involved pricing plan depending on the size of the project.

It doesn't hurt our project if we decide not to use it, but I could see it becoming more useful at a larger scale.
The current structure of Senior Forum is fairly straightforward, and we shouldn't need heavy error handling in Iteration 2. Once the website is live and has active users, though, there may be a need to implement it.


## Sources
- [Sentry Website](https://sentry.io/about/?utm_source=google&utm_medium=cpc&utm_id={19655969969}&utm_campaign=Google_Search_Brand_NORM_Alpha&utm_content=g&utm_term=sentry%20platform&gad_source=1&gad_campaignid=19655969969&gbraid=0AAAAADua1WKAv0fCXJQVBpzu58OQURDhI&gclid=CjwKCAjww-3VBhAcEiwAwUUIuzLL1qsmHtG-C5SlZzrG7wWv3nEnyzvxP3JdXTtp3JDgCeynduc8SBoCHJ0QAvD_BwE)
- [What Is Sentry?](https://www.sentry.help/en/articles/13964374-what-is-sentry)
- [Sentry - Django for Python](https://docs.sentry.io/platforms/python/integrations/django/)
- [Misago Sentry Reference](https://github.com/rafalp/misago_docker/blob/v1/README.md)
- [Sentry Chatbot](https://sentry.io/no-marketing-mode/)
- [Sentry Pricing](https://sentry.io/pricing/?utm_source=google&utm_medium=cpc&utm_id={24256653540}&utm_campaign=Google_Search_Brand_NORM_Alpha_MaxConversions&utm_content=g&utm_term=sentry%20cost&gad_source=1&gad_campaignid=24256653540&gbraid=0AAAAADua1WJaWrIEaGwmz0M61-hMIuD14&gclid=CjwKCAjww-3VBhAcEiwAwUUIu5oXsqbSBttGsbeAPSmhxeSnuHxPS_O_2UHYactzRExdsDWiss-vdhoC0gQQAvD_BwE)