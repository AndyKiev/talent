# E2E Coverage Registry

The source of truth for which modules have automated E2E coverage.
Levels: **FULL** = smoke + happy-path CRUD/flow · **SMOKE** = page-load only · **NONE** = manual verification only.

| Module | Routes | Playwright specs | API tests | Level | Last synced |
|---|---|---|---|---|---|
| auth (login, /jwt/users/me, /jwt/users/me/lang) | /auth/login | tests/fe/auth/login.spec.ts | backend/tests/api/test_auth.py | FULL | 2026-12-04 |
| auth (silent token refresh) | any authed route | tests/fe/auth/token_refresh.spec.ts | — | FULL | 2026-07-27 |
| access rights (guards, regular fallback group, access-test context) | any guarded route | — | backend/tests/api/test_access_rights.py | FULL (API) | 2026-12-04 |
| app shell / main menu | / (default-menu forward) | tests/fe/smoke/app_shell.spec.ts | — | SMOKE | 2026-07-18 |
| all static pages (breadcrumb + render sweep) | 47 static routes, see the spec's ROUTES list | tests/fe/smoke/pages.spec.ts | — | SMOKE | 2026-07-29 |
| admin / department_categories | /admin/department_categories | tests/fe/admin/department_categories.spec.ts | backend/tests/api/test_department_categories.py | FULL | 2026-07-18 |
| admin / department_types | /admin/department_types | tests/fe/admin/department_types.spec.ts | backend/tests/api/test_department_types.py | FULL (+ parental link cycle guard; organigram tab manual) | 2026-10-15 |
| admin / jobs | /admin/jobs_group/jobs | tests/fe/admin/jobs.spec.ts | backend/tests/api/test_jobs.py | FULL | 2026-07-20 |
| admin / job_groups | /admin/jobs_group/job_groups | tests/fe/admin/job_groups.spec.ts | backend/tests/api/test_job_groups.py | FULL | 2026-07-20 |
| admin / job_group_types | /admin/jobs_group/job_group_types | tests/fe/admin/job_group_types.spec.ts | backend/tests/api/test_job_group_types.py | FULL | 2026-07-20 |
| admin / talent_statuses | /admin/talent/statuses | tests/fe/admin/talent_statuses.spec.ts | backend/tests/api/test_talent_statuses.py | FULL | 2026-07-20 |
| admin / talent_periods | /admin/talent/periods | tests/fe/admin/talent_periods.spec.ts | backend/tests/api/test_talent_periods.py | FULL | 2026-07-20 |
| admin / talent_status_period_links | /admin/talent/status_period_links | tests/fe/admin/talent_status_period_links.spec.ts | backend/tests/api/test_talent_status_period_links.py | FULL | 2026-10-03 |
| admin / user_group_types | /admin/user_groups_group/user_group_types | tests/fe/admin/user_group_types.spec.ts | backend/tests/api/test_user_group_types.py | FULL | 2026-07-20 |
| admin / user_groups | /admin/user_groups_group/user_groups | tests/fe/admin/user_groups.spec.ts | backend/tests/api/test_user_groups.py | FULL | 2026-07-20 |
| admin / employee_event_types | /admin/employee_events/employee_event_types | tests/fe/admin/employee_event_types.spec.ts | backend/tests/api/test_employee_event_types.py | FULL | 2026-07-20 |
| admin / employee_event_direction_types | /admin/employee_events/employee_event_direction_types | tests/fe/admin/employee_event_direction_types.spec.ts | backend/tests/api/test_employee_event_direction_types.py | FULL | 2026-07-20 |
| admin / employee_event_statuses | /admin/employee_events/employee_event_statuses | tests/fe/admin/employee_event_statuses.spec.ts | backend/tests/api/test_employee_event_statuses.py | FULL | 2026-07-20 |
| admin / review_dimensions | /admin/people_review/review_setup/dimensions/list | tests/fe/admin/review_dimensions.spec.ts | backend/tests/api/test_review_dimensions.py | FULL | 2026-07-20 |
| admin / review_levels | /admin/people_review/review_setup/levels/list | tests/fe/admin/review_levels.spec.ts | backend/tests/api/test_review_levels.py | FULL | 2026-07-20 |
| admin / review_session_statuses | (API only) | — | backend/tests/api/test_review_session_statuses.py | FULL (API) | 2026-07-20 |
| admin / plan_session_statuses | /admin/planning_setup/plan_session_status | tests/fe/admin/plan_session_statuses.spec.ts | backend/tests/api/test_plan_session_statuses.py | FULL | 2026-07-20 |
| admin / plan_category_defaults | /admin/planning_setup/plan_category_defaults | tests/fe/admin/plan_category_defaults.spec.ts | backend/tests/api/test_plan_category_defaults.py | FULL | 2026-07-20 |
| admin / plan_scope_defaults | /admin/planning_setup/plan_scope_defaults | tests/fe/admin/plan_scope_defaults.spec.ts | backend/tests/api/test_plan_scope_defaults.py | FULL | 2026-07-20 |
| admin / training_categories | /admin/training/categories | tests/fe/admin/training_categories.spec.ts | backend/tests/api/test_training_categories.py | FULL | 2026-07-20 |
| admin / employee_training_statuses | /admin/training/statuses | tests/fe/admin/employee_training_statuses.spec.ts | backend/tests/api/test_employee_training_statuses.py | FULL | 2026-07-20 |
| admin / recruitment_dimensions | (API only) | — | backend/tests/api/test_recruitment_dimensions.py | FULL (API) | 2026-07-20 |
| admin / recruitment_candidate_sources | (API only) | — | backend/tests/api/test_recruitment_candidate_sources.py | FULL (API) | 2026-07-20 |
| department_job_targets (headcount plan) | (API only) | — | backend/tests/api/test_department_job_targets.py | FULL (API) | 2026-07-27 |
| person_events (surname change) | (API only; UI lives on /employees/$employeeId/summary) | — | backend/tests/api/test_person_events.py | FULL (API) | 2026-07-30 |
| admin / other essences (persons, structure) | /admin/... | smoke only (tests/fe/smoke/pages.spec.ts) | — | SMOKE (structure organigram manual) | 2026-10-16 |
| employees | /employees, /employees/$employeeId/* (summary, events, career_history, departments, responsibility_history, talent_audit, trainings), /employees/headcount_plan | — | backend/tests/api/test_employees.py (create/activation, update, delete + force cascade, groups, guards), backend/tests/api/test_employee_events.py (events, changes, apply/revert, guards) | FULL (API) | 2026-12-04 |
| employees / talent_employees | /employees/talent_employees | — | backend/tests/api/test_talent_roster.py (written, not yet run) | NONE | — |
| talent audit (audits, jobs, interviews, roster) | /employees/$employeeId/talent_audit (API only here) | — | backend/tests/api/test_talent_audit.py (written against uncommitted model edits) | FULL (API) | 2026-12-04 |
| people review | /people_review, /people_review/my, /people_review/$sessionId, .../employee/$employeeId | — | backend/tests/api/test_people_review_roster.py (roster + detail load, session list employee_count), backend/tests/api/test_people_review_lifecycle.py (session + employee status lifecycle, delete) | FULL (API, lifecycle) | 2026-12-04 |
| planning | /planning, /planning/$sessionId | — | backend/tests/api/test_planning.py (session lifecycle, scopes, resync, report, guards) | FULL (API) | 2026-12-04 |
| recruitment | /recruitment, /recruitment/$taskId/* (board, details, requirements), /recruitment_board, /recruitment_dashboard | — | backend/tests/api/test_recruitment.py (tasks, applications, interviews, interviewer access) | FULL (API) | 2026-12-04 |
| recruitment_candidates (CRUD) | (API only; UI lives on /candidates) | — | backend/tests/api/test_recruitment_candidates.py | FULL (API) | 2026-10-03 |
| candidates | /candidates, /candidates/$candidateId | — | — | NONE | — |
| interviews | /interviews | — | — | NONE | — |
| training_types (CRUD) | (API only; UI lives on /admin/training/types) | — | backend/tests/api/test_training_types.py | FULL (API) | 2026-10-03 |
| training | /training, /training/state | — | — | NONE | — |
| testing (coverage report) | (API only; UI on /admin/testing) | — | backend/tests/api/test_testing.py | FULL (API) | 2026-10-03 |
| process roles (processes, roles, holders, links, active context, people review visibility) | (API only; UI on /developer/process_roles) | — | backend/tests/api/test_process_roles.py | FULL (API) | 2026-12-04 |
| developer | /developer/* (audit_log, catalog, security, settings, translations, process_roles, event_apply) | — | — | NONE | — |
| settings | /settings, /settings/$groupKey | — | — | NONE | — |

## How to update

- Any change touching a **covered** module (FULL/SMOKE): update the listed specs to match the feature, run them, bump **Last synced**.
- Adding coverage to a NONE module: copy the pilot pattern (`tests/fe/admin/department_categories.spec.ts` + `backend/tests/api/test_department_categories.py` via `run_crud_lifecycle`), add the row here, register the essence in `backend/tests/cleanup_e2e_data.py` `CLEANUP_TARGETS`. New Playwright specs always go under `tests/fe/<group>/` (never bare `tests/<group>/`) — see the `/e2e` skill for why.
- Splitting a row: when a module gains multiple specs, one row per sub-area is fine.

Rules and commands live in the `/e2e` skill (`.claude/skills/e2e/SKILL.md`).
The program brief (target, increment loop, rollout order, metrics) is `e2e/ROADMAP.md`.

Known env pitfall: "Executable doesn't exist" = browser binaries missing from
`%LOCALAPPDATA%\ms-playwright` — the USER must run `cd e2e; npx playwright
install chromium` themselves (AI-agent installs land in sandbox storage the
user's shell never sees). Details: TESTING.md Troubleshooting + ROADMAP.md.

Running/filtering: `npx playwright test fe` (frontend only) / `npx playwright test be` (backend pytest, bridged) — see the `/e2e` skill Commands section for how this works and its one caveat.
