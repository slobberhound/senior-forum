
# Senior Forum Testing Plan

**Project:** Senior Forum  
**Document Type:** Testing Plan and Testing Guide  
**Repository:** https://github.com/slobberhound/senior-forum  
**Audience:** Developers, testers, project reviewers, and maintainers
By: Amya Scott
---

## 1. Scope and Objectives 

### Purpose

This document explains how to prepare a Senior Forum testing environment, run automated tests, manually verify important workflows, record results, and report problems.

Senior Forum is a discussion forum designed to support people who care for older adults. Testing helps ensure that the forum and its custom features work as expected and that changes do not introduce regressions.

### Testing Objectives

- Verify that new code behaves as expected.
- Identify bugs before changes are merged.
- Confirm that custom plugins handle valid and invalid inputs.
- Verify interactions between the application and its dependencies.
- Ensure user content is handled correctly.
- Confirm that errors are handled safely.
- Document test results and unresolved issues.

### Testing Scope

The testing plan covers these areas when implemented and available in the current branch:

| Feature | Testing Objective |
|---|---|
| AI Moderation | Verify content analysis, expected review results, and error handling. |
| AI Text Cleanup | Verify that grammar and readability improve without changing meaning or adding facts. |
| Geolocation | Verify valid inputs, invalid inputs, and unavailable location data. |
| Voice-to-Text | Verify microphone permissions, speech recognition, text insertion, and error handling. |
| Core Forum | Verify discussion viewing, posting, editing, and permissions. |
| Backend and Plugins | Verify service logic, imports, and plugin loading. |
| Docker Integration | Verify that required services start and communicate correctly. |
| Frontend | Verify controls, feedback, and supported browser behavior. |
| GitHub Actions | Verify automated checks triggered by pushes and pull requests. |

**Note:** The features listed above represent intended testing coverage. Confirm that each feature and its associated tests exist in the branch being evaluated before reporting it as tested.

---

## 2. Test Environment Setup 

### Required Software

| Software | Purpose | Verification Command |
|---|---|---|
| Git | Repository and version control | `git --version` |
| Python 3 | Python tests and backend code | `python3 --version` |
| Docker | Running application services | `docker --version` |
| Docker Compose | Managing containers | `docker compose version` |
| Node.js | Frontend tooling, if required | `node --version` |
| npm | JavaScript dependencies, if required | `npm --version` |
| Supported Browser | Manual interface testing | Check browser version |

Use the versions specified by the project's configuration files whenever available.

### Obtain the Repository

If the repository is not already on your computer:

```bash
git clone https://github.com/slobberhound/senior-forum.git
cd senior-forum
```

If you already have the repository:

```bash
cd ~/Desktop/senior-forum
git status
git branch --show-current
```

Confirm that you are working on the correct branch before running tests.

### Inspect Project Configuration

From the repository root, inspect the available configuration and test files:

```bash
ls
```

```bash
find . -maxdepth 3 -type f \
  \( -name "docker-compose.yml" \
     -o -name "docker-compose.yaml" \
     -o -name "pyproject.toml" \
     -o -name "pytest.ini" \
     -o -name "package.json" \
     -o -name "requirements.txt" \) \
  -not -path "*/node_modules/*"
```

Review the Docker Compose file, dependency files, test configuration, and plugin directories before running tests.

### Environment Variables and Secrets

- Use a local `.env` file when required by the project.
- Follow the variable names in the project's example configuration.
- Never commit API keys, passwords, access tokens, or production secrets.
- Do not include secret values in test logs, screenshots, or GitHub issues.
- Use synthetic test data rather than real personal or medical information.
- If a required variable is missing, record its name without revealing its value.

### Start Local Services

If the active Docker Compose file is located at `forum/Frontend/docker-compose.yaml`, run:

```bash
cd forum/Frontend
docker compose config
docker compose up -d
docker compose ps
```

View recent service logs with:

```bash
docker compose logs --tail=100
```

Use the Compose file and service names that actually exist in your current branch. A running container does not automatically mean that the application is healthy.

---

## 3. Run Instructions (15 Points)

### Check Repository Changes

From the repository root:

```bash
git status --short
git diff --check
```

Review the changes and confirm that no unintended files or secrets are included.

### Run AI Moderation Analyzer Tests

The following command has been used successfully for the AI moderation analyzer tests:

```bash
PYTHONPATH=forum/plugins/senior-forum \
python3 -m unittest ai_moderation.tests.test_analyzer -v
```

Run this command from the repository root.

If the module cannot be found, confirm that the test file exists in the current branch and check the Python import path.

### Discover Available Tests

Find Python tests in the custom plugins:

```bash
find forum/plugins/senior-forum -type f \
  -name"test*.py"-o-name"*test.py" \
  -not -path "*/__pycache__/*" | sort
```

Find backend and frontend test files:

```bash
find forum/Frontend -type f \
  \( -name "test_*.py" \
     -o -name "*_test.py" \
     -o -name "*.test.js" \
     -o -name "*.test.jsx" \
     -o -name "*.spec.js" \
     -o -name "*.spec.jsx" \) \
  -not -path "*/node_modules/*" \
  -not -path "*/__pycache__/*" | sort
```

Use the test runner and working directory required by the discovered test configuration.

### Run Additional AI Moderation Tests

If the current branch contains a service test module, inspect its name and run it using the appropriate command.

For example, only if this module exists:

```bash
PYTHONPATH=forum/plugins/senior-forum \
python3 -m unittest ai_moderation.tests.test_service -v
```

Do not report this test as passed unless it was actually executed.

### Run Docker-Based Tests

If the project's test dependencies are installed inside Docker, run tests in the appropriate container.

First inspect the running services:

```bash
cd forum/Frontend
docker compose ps
```

If the `misago` service exists and has the required test dependencies, a test command may look like:

```bash
docker compose exec misago python -m pytest
```

Confirm the actual test configuration before using this command. If the container lacks the required test runner, document the environment issue.

### Run Frontend Tests

Locate the available package configuration:

```bash
find . -name package.json \
  -not -path "*/node_modules/*" -print
```

Open the relevant `package.json` and use its defined test script. Run `npm test` only if that script is configured.

If no automated frontend tests exist, use the manual test cases in Section 5 and document the limitation.

### Check GitHub Actions

1. Push the intended branch to GitHub.
2. Open the repository's **Actions** tab.
3. Select the workflow associated with the push or pull request.
4. Open the workflow run.
5. Review each job and its logs.
6. Investigate failures before requesting a merge.
7. Record the workflow result.

Only report a workflow as passing after it has completed successfully.

### Record Test Results

Record the following information for each test run:

- Date and tester.
- Branch and commit hash.
- Test command or manual test ID.
- Result.
- Failure details, if applicable.
- Related GitHub issue or pull request.

Use these commands to identify the current branch and commit:

```bash
git branch --show-current
git rev-parse --short HEAD
```

---

## 4. Test Case Inventory 

The following inventory identifies important test scenarios. Verify that each associated test exists before reporting it as automated coverage.

### Automated Test Inventory

| Test ID | Feature | Test Objective | Expected Result |
|---|---|---|---|
| AUTO-01 | AI Moderation | Test ordinary caregiver discussion content. | The analyzer handles normal content according to its assertions. |
| AUTO-02 | AI Moderation | Test content expected to be flagged. | The analyzer returns the expected structured result. |
| AUTO-03 | AI Moderation | Test invalid or malformed results. | Invalid results are rejected or handled safely. |
| AUTO-04 | AI Moderation Service | Test service behavior and errors. | The service responds as expected by its tests. |
| AUTO-05 | Text Cleanup | Test preservation of meaning and important details. | Output follows the cleanup rules without inventing facts. |
| AUTO-06 | Geolocation | Test valid and invalid location inputs. | Results match expectations and errors are handled safely. |
| AUTO-07 | Voice-to-Text | Test available JavaScript logic. | Configured automated tests pass. |
| AUTO-08 | Core Forum | Run relevant existing forum tests. | No relevant regression is found. |
| AUTO-09 | Frontend | Run available frontend tests. | The configured test command succeeds. |
| AUTO-10 | GitHub Actions | Inspect automated validation. | Required workflow jobs complete successfully. |

### Functional and Integration Test Inventory

| Test ID | Feature | Test Objective | Expected Result |
|---|---|---|---|
| INT-01 | Application Startup | Start local services. | Required services start without unresolved configuration errors. |
| INT-02 | Database | Verify database connectivity. | The application completes the tested database operation. |
| INT-03 | Redis | Verify Redis-dependent functionality. | The relevant feature works when Redis is available. |
| INT-04 | Plugin Loading | Start the application with the relevant plugin enabled. | The plugin loads without initialization errors. |
| INT-05 | Forum Posting | Create a test post. | The post is saved and displayed as expected. |
| INT-06 | Permissions | Test accounts with different roles. | Actions follow configured permissions. |
| INT-07 | External AI Service | Test valid responses and service failures. | Responses are handled safely and errors are visible. |
| INT-08 | Browser Compatibility | Test relevant features in supported browsers. | Controls behave as documented. |

### Detailed Test Record Template

Use this template for each test that requires a full record:

| Field | Details |
|---|---|
| Test ID | Unique identifier |
| Test Name | Name of the test |
| Feature | Component being tested |
| Preconditions | Required services, accounts, or configuration |
| Steps or Command | Exact actions performed |
| Input Data | Safe, non-sensitive sample data |
| Expected Result | What should happen |
| Actual Result | What happened |
| Status | Pass, Fail, Blocked, or Not Run |
| Evidence | Sanitized logs, screenshots, or CI link |
| Follow-up | Related issue or pull request |

---

## 5. Manual Test Cases 

Run manual tests in a local or designated test environment using synthetic content and test accounts.

### MAN-01: Application Startup

**Preconditions:** Required dependencies and environment variables are configured.

1. Start the configured Docker services.
2. Check the status of the services.
3. Open the local application URL specified by the project.
4. Review logs if the application does not load.

**Expected Result:** The application loads and the required services are available.

### MAN-02: Sign In and Forum Navigation

**Preconditions:** A local test account exists.

1. Open the forum.
2. Sign in using the test account.
3. Navigate to the discussion list.
4. Open a discussion.
5. Sign out and check that protected actions require authentication where appropriate.

**Expected Result:** Navigation and authentication behave according to the configured permissions.

### MAN-03: Create a Discussion or Reply

**Preconditions:** The test account has permission to post.

1. Open an appropriate discussion area.
2. Create a post using harmless sample text.
3. Submit the post.
4. Confirm that it appears in the expected location.
5. Refresh the page.

**Expected Result:** The post is saved and remains visible after refreshing.

### MAN-04: AI Moderation — Normal Content

**Preconditions:** The moderation feature is enabled and any required test credentials are configured.

1. Prepare a harmless, synthetic caregiver discussion.
2. Submit it through the available moderation analysis workflow.
3. Inspect the result.
4. Compare the result with the project's expected behavior.

**Expected Result:** The analyzer handles ordinary content according to its documented rules.

### MAN-05: AI Moderation — Content for Review

**Preconditions:** The moderation feature is available in the test environment.

1. Prepare a clearly labeled synthetic example that should be escalated for review.
2. Submit it through the test moderation workflow.
3. Inspect the structured result.
4. Verify any implemented review or flagging integration.

**Expected Result:** The feature produces the expected review signal. Do not assume that a post or user is automatically flagged unless that behavior has been implemented and verified.

### MAN-06: AI Moderation — Error Handling

**Preconditions:** A mock, unit test, or controlled test configuration can simulate a service failure or invalid response.

1. Trigger the failure scenario using the approved test method.
2. Observe the application's response.
3. Inspect sanitized logs.
4. Confirm that an invalid result is not treated as a valid moderation decision.

**Expected Result:** The error is handled safely and does not trigger an unsupported moderation action.

### MAN-07: AI Text Cleanup

1. Enter harmless sample text containing spelling or grammar mistakes.
2. Include synthetic names, dates, or numbers that should remain unchanged.
3. Run the cleanup feature.
4. Compare the original and cleaned text.
5. Review the result before submitting it.

**Expected Result:** Readability improves without changing the intended meaning or inventing facts. Important details should remain unchanged where preservation is required by the feature.

### MAN-08: Text Cleanup — Empty and Unusual Inputs

1. Test empty input and whitespace-only input.
2. Test longer harmless text.
3. Test punctuation, line breaks, and supported formatting.
4. Observe validation messages and results.

**Expected Result:** Invalid inputs are handled consistently, and the application does not crash or corrupt content.

### MAN-09: Geolocation

**Preconditions:** The geolocation plugin and required configuration are enabled.

1. Use a non-sensitive test location or approved test fixture.
2. Run the geolocation workflow.
3. Compare the result with the expected output.
4. Repeat with malformed or unavailable location data.
5. Check the resulting error message.

**Expected Result:** Valid inputs follow the documented behavior, and invalid or unavailable data is handled safely.

### MAN-10: Voice-to-Text

**Preconditions:** A supported browser, microphone, and microphone permission are available.

1. Open the page containing the voice-to-text control.
2. Grant microphone permission when appropriate.
3. Activate the microphone control.
4. Speak a short, harmless sentence.
5. Stop recognition using the available control.
6. Verify that the recognized text appears in the intended input.
7. Review and edit the text before submitting it.

**Expected Result:** Recognized text appears in the correct field, remains editable, and is not submitted unexpectedly.

### MAN-11: Voice-to-Text — Unsupported Browser or Denied Permission

1. Use a browser that does not support the required recognition API, or deny microphone permission.
2. Attempt to activate voice-to-text.
3. Observe the application's response.

**Expected Result:** The user receives understandable feedback, and the rest of the interface remains usable.

### MAN-12: Accessibility and Keyboard Use

1. Navigate the main controls using the keyboard.
2. Confirm that keyboard focus is visible.
3. Check that important controls have understandable labels.
4. Review error and status messages.
5. Confirm that users can type normally if voice recognition is unavailable.

**Expected Result:** Core workflows remain usable without requiring a microphone or mouse.

### MAN-13: User Roles and Permissions

1. Sign in with test accounts representing available roles.
2. Attempt actions permitted for each role.
3. Attempt an action that should be restricted.
4. Verify any implemented moderation review workflow.

**Expected Result:** Actions follow the configured role permissions.

### MAN-14: Data Persistence After Restart

**Preconditions:** A disposable local test environment is available.

1. Create a test post or other test record.
2. Confirm that it is visible.
3. Restart the relevant local services without deleting data volumes.
4. Reopen the application.
5. Check that the record remains available.

**Expected Result:** Data persists across the service restart when the configured database and storage are intended to persist.

This check does not replace backup or disaster-recovery testing.

---

## 6. Pass/Fail Criteria 

### Status Definitions

| Status | Definition |
|---|---|
| **PASS** | The test ran and the observed result matched the expected result. |
| **FAIL** | The test ran and the observed result did not match expectations. |
| **BLOCKED** | The test could not be completed because of a dependency, configuration, permission, or environment problem. |
| **NOT RUN** | The test has not been attempted. |
| **NOT APPLICABLE** | The test does not apply to the feature or configuration being evaluated. Provide a reason. |

### Passing a Test

A test passes only when:

- Its preconditions are met.
- The specified command or steps were actually performed.
- The observed result matches the expected result.
- Relevant assertions pass.
- No unresolved failure is hidden by an ignored error or skipped step.

A passing unit test suite does not prove that every integration, manual, security, or accessibility requirement has passed.

### Failing a Test

Mark a test as failed if:

- An assertion fails.
- A required feature crashes during a valid test.
- The application returns incorrect or missing data.
- User input is unexpectedly lost.
- AI cleanup changes important information contrary to requirements.
- Permissions allow a restricted action.
- The application performs an unexpected action, such as submitting content without confirmation.

Include reproduction steps and sanitized evidence.

### Blocked Tests

Do not label blocked tests as passed. Record what prevented testing and what is needed to continue. Never expose secret values when reporting a blocker.

### Pull Request Requirements

Before requesting review:

- Run tests relevant to the changed code.
- Run broader available tests when practical.
- Check the diff for unintended files and secrets.
- Review GitHub Actions results.
- Report failed, blocked, and unrun tests honestly.
- Link known defects and explain remaining risks.

---

## 7. Limitations and Caveats 

### AI Output Is Not Guaranteed to Be Correct

AI moderation and text cleanup can make mistakes. Moderation can miss harmful content or flag acceptable content. Cleanup can change meaning or remove details. A finite set of tests cannot guarantee correctness for every possible input.

### External Services and API Credentials

AI and geolocation features may depend on external services, credentials, quotas, network access, or provider availability. Mark tests as blocked when required services cannot be reached. Use mocks or fixtures for repeatable unit tests where practical.

### Browser-Specific Voice Recognition

Voice-to-text behavior depends on browser support, microphone permissions, hardware, language, network conditions, and background noise. A passing JavaScript test does not prove compatibility with every browser or device.

### Branch Differences

Plugins, test files, and commands may differ between branches. Verify that a module, plugin, test file, and configuration exist in the current commit before claiming coverage.

### Unit Tests Do Not Replace Integration Tests

Unit tests may not cover database access, Redis, Docker networking, plugin initialization, frontend-to-backend communication, or real browser behavior. Run integration and manual tests where available.

### Test Data and Privacy

Use synthetic names, posts, and locations. Do not include real caregiver stories, health information, passwords, API keys, or private user details in prompts, logs, screenshots, or issues.

### Moderation Integration Must Be Verified

An AI analyzer that returns a result is not necessarily connected to the forum's post-flagging or moderator workflow. Test the analyzer, service, storage, and user interface separately where applicable. Document whether a result is returned, stored, displayed to moderators, or used to trigger another action.

### Local Testing Is Not Production Testing

A local Docker environment may differ from deployment in configuration, data, networking, and provider settings. Passing local tests does not replace deployment verification, backup testing, or production monitoring.

### Incomplete Test Coverage

Some features may not have automated tests. Record those gaps and use documented manual checks where practical. Do not claim full test coverage unless it has been measured and its scope is stated.

---

## 8. Troubleshooting

| Problem | Suggested Checks |
|---|---|
| Python cannot import a module | Check the working directory, module name, and `PYTHONPATH`. |
| Test module cannot be found | Search for the test file and confirm that it exists in the current branch. |
| Docker service will not start | Run `docker compose config`, `docker compose ps`, and inspect recent logs. Check missing variables and port conflicts. |
| Database connection fails | Confirm that the database is running and the local configuration uses the correct service hostname. |
| Redis-dependent feature fails | Confirm Redis is running and the application uses the correct service hostname. |
| AI feature returns an error | Check required variables, provider availability, network access, and test permissions. Never share key values. |
| Voice-to-text does not start | Check browser support, microphone permissions, device input selection, and page security requirements. |
| Frontend test command fails | Inspect `package.json` and use the test script actually defined. |
| CI fails while local tests pass | Compare branches, dependency versions, configuration, and test commands. Inspect the failed CI step. |
| Logs contain secrets | Do not share the logs. Redact sensitive values and notify a maintainer if a credential may have been exposed. |

---

## 9. Bug Reporting

When a test fails, create or update a GitHub issue following the repository's normal process.

Include:

1. A descriptive title.
2. Branch and short commit hash.
3. Environment and relevant software versions.
4. Test ID or command.
5. Steps to reproduce.
6. Expected behavior.
7. Actual behavior.
8. Sanitized logs or screenshots.
9. Whether the problem is repeatable.
10. Related pull request, if applicable.

Never include API keys, passwords, private addresses, or sensitive forum content.

### Bug Report Template

```text
Title:
Test ID:
Branch / commit:
Environment:
Steps to reproduce:
Expected result:
Actual result:
Frequency:
Sanitized evidence:
Related PR:
```

---

## 10. Test Completion Checklist

- [ ] Confirmed the intended branch and commit.
- [ ] Reviewed the diff for unintended files and secrets.
- [ ] Verified relevant test files exist in the current branch.
- [ ] Ran automated tests relevant to the change.
- [ ] Ran applicable integration tests.
- [ ] Completed applicable manual tests.
- [ ] Recorded statuses accurately.
- [ ] Reviewed GitHub Actions results.
- [ ] Documented limitations and untested behavior.
- [ ] Created or linked issues for failures.
- [ ] Checked that evidence contains no secrets or sensitive data.
- [ ] Summarized results in the pull request.

---

## 11. Maintaining This Guide

Update this document when test files, plugins, environment variables, dependencies, supported browsers, or CI workflows change.

When adding a feature:

1. Add automated tests where practical.
2. Add a test inventory row with a unique ID.
3. Add manual test steps for user-visible behavior.
4. Document expected results and failure conditions.
5. Record external dependencies and known limitations.
6. Verify commands on the current branch before documenting them as confirmed.

**Final reminder:** This document is a testing plan, not a test report. Record actual results for the specific branch and commit being reviewed.

