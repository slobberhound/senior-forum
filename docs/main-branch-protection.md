# Main Branch Protection Rules

## Purpose

The purpose of these branch protection rules is to protect the main branch from unauthorized, unreviewed, or potentially unsafe changes.

## Protection Rules

The main branch is configured with the following protections:

- Changes to main must be submitted through a pull request.
- Direct pushes to main are restricted.
- Pull requests must receive the required approval before merging.
- Required status checks must pass before changes can be merged.
- Branch protection rules apply to contributors making changes to main.

## Expected Workflow

1. Create a feature branch from main.
2. Make and commit changes on the feature branch.
3. Push the feature branch to GitHub.
4. Open a pull request targeting main.
5. Complete the required review and status checks.
6. Merge the pull request only after all requirements are satisfied.

## Evidence

The GitHub repository's branch protection configuration should be verified under:

**Repository → Settings → Rules → Rulesets**

Evidence of the configured rules should be included with this document, such as screenshots of the active ruleset.

## Acceptance Criteria

This deliverable is accepted if:

- The main branch has an active GitHub ruleset.
- Direct changes to `main` are appropriately restricted.
- Pull request and review requirements are configured.
- Required checks are configured where applicable.
- This documentation is provided as a Markdown (.md) document.
