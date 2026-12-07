# ADR 0008: Institutions, user management and the activity log

- **Status:** accepted
- **Date:** 2026-12-07
- **Code:**
  - `backend/app/accounts/users.py`: account rules shared by the API and the CLI
  - `backend/app/activity/`: `record.py` (audit log), `stats.py` (usage statistics)
  - `backend/app/api/`: `auth.py`, `users.py`, `activity.py`, `platform.py`, `deps.py`
  - `backend/alembic/versions/0006_accounts_and_activity.py`

## Context

The MVP had two roles and a CLI command to create the first admin. A real deployment serves
several universities. Someone has to:

- add each institution;
- let each institution manage its own people;
- see what happens in the system.

At the same time, student work must stay inside its institution (CLAUDE.md principle 3).

## Decisions

1. **Three roles.**

   | Role | Belongs to | Can |
   |---|---|---|
   | `lecturer` | one institution | upload, analyse, review its own documents |
   | `admin` | one institution | everything a lecturer can, for the whole institution, plus manage its people, repository, activity log and statistics |
   | `platform_admin` | no institution | create, rename and suspend institutions; manage users of any institution; read account events |

2. **Platform admins never see documents.**
   - Every document, analysis and report endpoint answers 403 for them.
   - They see counts per institution, never titles or text.
   - In the activity log they see only account events: logins, users and institutions.
   - Platform admins are created with the CLI only (`create-platform-admin`). The API cannot
     give that role.

3. **Creating an institution creates its first admin in the same request.** That admin then adds
   everyone else. `create-admin --institution NAME` stays as a shortcut for a single-institution
   install. It now requires the institution, because every non-platform user must belong to one.

4. **Deactivate, never delete.**
   - `users.is_active` and `institutions.is_active` switch accounts off. A user's documents and
     analyses stay.
   - The check runs on every request, so a deactivated user or a suspended institution is
     logged out at once, not when the token expires.
   - Rules that stop lock-outs:
     - an admin cannot deactivate or demote themselves;
     - an institution always keeps at least one active admin.

5. **Ending sessions on a password change: `users.token_version`.**
   - Every token carries `ver`.
   - A password change or an admin reset increments the column, and every older token stops
     working.
   - The person who changed their own password gets a new token in the response.
   - We first compared the token's `iat` with `password_changed_at`. JWT times have whole-second
     precision, so a token issued in the same second as a reset survived. A counter is exact.
   - `password_changed_at` stays as information.

6. **Login messages.**
   - A wrong password and an unknown email give the same 401 response.
   - "This account is not active" (403) is said only after a correct password, so it does not
     reveal which emails exist.

7. **Audit log: the `activity_events` table.**
   - Rows are only added. Each row is written in the same transaction as the action, so an action
     and its entry are saved together or not at all.
   - Events recorded:
     - logins, and failed logins for known accounts;
     - password changes and resets;
     - user and institution changes;
     - uploads;
     - analyses started;
     - match and source exclusions;
     - PDF exports;
     - repository additions and removals.
   - Details are short facts: a title, the fields that changed, a source reference. They are
     clipped to 300 characters. They never hold document text or passwords.
   - Failed logins for unknown emails are not stored: they belong to no institution.

8. **Usage statistics: `GET /stats`, institution admins only.** The response holds:
   - totals: users, active users, documents checked, analyses and repository documents;
   - each person's documents, analyses and last login;
   - documents and analyses per month for the last 1 to 24 months.

   Months are counted in Python from the timestamps. That works the same on PostgreSQL and on
   the SQLite unit tests, and an institution's volume is small.

9. **An admin sees a lecturer's work** through:
   - `GET /documents?uploaded_by=<user id>`;
   - `GET /documents/{id}/analyses`.

   Admins could already open every document in their institution, so no new permission was
   needed.

## Consequences

- `/auth/register` now takes `full_name`. A platform admin must also give `institution_id`.
- Tokens issued before this change have no `ver` claim, so they are rejected and everyone logs in
  again once.
- Migration 0006 does three things:
  - moves admins without an institution into "Default institution";
  - widens `users.role` to 14 characters;
  - replaces the role check constraint.
- Open:
  - there is no login rate limit yet;
  - the log is never pruned (add a retention rule before production);
  - there is no "forgot password" email: an admin resets the password instead.
