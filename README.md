# Online Support Ticket Management System

A session-authenticated REST API for users to create and manage support tickets, and for administrators to manage users, tickets, and ticket statistics. The application is built with FastAPI, SQLAlchemy, SQLite, Pydantic, and pytest.

## Features

- User registration and login with bcrypt password hashing.
- Starlette session cookies for authentication; no JWT is used.
- User and administrator role checks.
- Ticket creation, personal ticket listing, detail retrieval, full replacement, partial update, and deletion.
- User and administrator dashboards, user listing, and administrator ticket management.
- Pydantic request validation and password-free user response models.
- A per-user in-memory ticket-list cache with a 60-second expiry and mutation invalidation.
- Rotating application logs and safe HTTP responses for validation, database, and unexpected errors.
- Pytest coverage for cache behavior, MagicMock-based service replacement, health endpoints, and controlled exception cases.

## Technologies

| Area | Implementation |
| --- | --- |
| API | FastAPI |
| Database and ORM | SQLite and SQLAlchemy |
| Validation and serialization | Pydantic 2 |
| Authentication | Starlette `SessionMiddleware` |
| Password hashing | bcrypt |
| Logging | Python `logging` with rotating file output |
| Tests | pytest, FastAPI `TestClient`, and `unittest.mock.MagicMock` |
| API explorer | Swagger UI at `/docs` |

## Project Layout

```text
.
├── auth.py                  # Password hashing and session authorization dependencies
├── cache.py                 # Per-user ticket cache (60-second TTL)
├── crud.py                  # SQLAlchemy data operations
├── database.py              # Engine, session factory, and database dependency
├── logging_config.py        # Application log configuration
├── main.py                  # FastAPI app, exception handlers, and API routes
├── models.py                # Users and SupportTickets ORM models
├── schemas.py               # Pydantic request and response schemas
├── seed_admin.py            # Interactive administrator account setup
├── ticket_service.py        # Injectable ticket service used by routes and tests
├── tests/
│   ├── conftest.py          # In-memory SQLite test database and TestClient fixtures
│   ├── test_cache.py
│   ├── test_exceptions.py
│   └── test_mocking.py
├── logs/
│   └── application.log      # Created/updated when the app logs events
└── Submission/
	├── Pytest_Results/      # Saved test-result summaries
	└── Swagger_Screenshots/ # Scenario and supporting evidence
```

## Database

The application creates exactly two related tables:

- `Users`: account name, unique email, password hash, role, active state, and creation time.
- `SupportTickets`: title, description, category, priority, status, timestamps, and `user_id` foreign key.

The relationship is one-to-many: a user can own multiple tickets, and every ticket belongs to one user. SQLite foreign-key enforcement is enabled by the database connection setup. The schema is created automatically when the application starts outside the testing environment.

Ticket categories are `Technical`, `Billing`, and `General`. Priorities are `Low`, `Medium`, and `High`. Statuses are `Open`, `In Progress`, `Resolved`, and `Closed`.

## Install and Configure

Use Python and run these commands from the repository root. A virtual environment is recommended.

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create a `.env` file in the repository root. Generate a unique session secret with the command shown below, then put its output in `.env`; do not commit the secret.

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Example `.env` configuration:

```dotenv
SESSION_SECRET_KEY=replace_this_with_the_generated_secret
DATABASE_URL=sqlite:///./support_tickets.db
```

`SESSION_SECRET_KEY` is required. If `DATABASE_URL` is omitted, the application defaults to `sqlite:///./support_tickets.db`. You can use a different SQLAlchemy database URL for local development if the appropriate driver is installed. Do not put credentials or secrets in source code or logs.

## Run the Application

Start the API from the repository root with the virtual environment active:

```bash
uvicorn main:app --reload
```

- Swagger UI: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>
- Health check: <http://127.0.0.1:8000/health>

The login endpoint sets the `support_ticket_session` cookie. Swagger UI in the same browser session can send that cookie on subsequent requests. Use **Authorize** only if a browser/tool specifically asks for it; this API uses its session cookie, not a bearer token.

## Create an Administrator

Public registration always creates a normal user. Create the administrator separately using the interactive seeder:

```bash
python seed_admin.py
```

Enter the administrator name, email, and password when prompted. The password is requested without echoing it and stored as a hash. The seeder refuses a duplicate email. Start the server after setup, then sign in through `POST /login` using those credentials.

## API Endpoints

All protected routes require a successful login and the session cookie. Normal users can access only their own tickets. A ticket that does not exist and a ticket owned by someone else both return `404 Ticket not found` to avoid disclosing another user's resource. Administrator-only routes return `403` for a logged-in normal user and `401` when there is no valid session.

| Method | Path | Access | Purpose |
| --- | --- | --- | --- |
| `GET` | `/` | Public | Welcome/status response |
| `GET` | `/health` | Public | Health check |
| `POST` | `/register` | Public | Register a normal user |
| `POST` | `/login` | Public | Log in and set the session cookie |
| `POST` | `/logout` | Session | Clear the current session |
| `GET` | `/me` | Authenticated | Return the current user's safe profile |
| `GET` | `/dashboard` | Normal user | Ticket counts and recent personal tickets |
| `POST` | `/tickets` | Normal user | Create a ticket; owner comes from the session |
| `GET` | `/tickets` | Authenticated | List the current user's tickets; admins can access all only through admin listing |
| `GET` | `/tickets/{ticket_id}` | Authenticated | Retrieve an accessible ticket |
| `PUT` | `/tickets/{ticket_id}` | Owner or admin | Replace editable ticket fields |
| `PATCH` | `/tickets/{ticket_id}` | Owner or admin | Update only supplied ticket fields |
| `DELETE` | `/tickets/{ticket_id}` | Owner or admin | Delete an accessible ticket |
| `GET` | `/admin/dashboard` | Admin | User and ticket statistics |
| `GET` | `/admin/users` | Admin | List users without password hashes |
| `GET` | `/admin/tickets` | Admin | List all tickets with associated user details |
| `GET` | `/admin/tickets/{ticket_id}` | Admin | Retrieve one ticket with associated user details |
| `PATCH` | `/admin/tickets/{ticket_id}` | Admin | Update ticket status and/or priority |
| `DELETE` | `/admin/tickets/{ticket_id}` | Admin | Delete any ticket |

Registration requires a non-empty name, valid email, and password of at least eight characters. Ticket create/PUT requests require title, description, category, and priority. PATCH requests accept only the fields being changed and reject empty or null updates. `user_id` is not accepted as a way to set ticket ownership.

## Run Tests

```bash
pytest -v
```

The test fixtures create an in-memory SQLite database and override the application's database dependency; they do not use or overwrite the normal `support_tickets.db` file. The suite includes cache hit/miss, expiry, user isolation and invalidation tests; MagicMock tests for ticket retrieval, not-found, creation, and a controlled exception; and controlled exception handling tests for E01-E06. Test summaries are also saved in `Submission/Pytest_Results/`.

## Logs and Evidence

Application events are written to `logs/application.log` with timestamps and levels. The log rotates at 5 MB and retains up to three backups. It records operational details without logging passwords, password hashes, or session secrets.

Screenshots are grouped under [`Submission/Swagger_Screenshots/`](Submission/Swagger_Screenshots/):

- [Positive scenarios](Submission/Swagger_Screenshots/Positive/)
- [Negative scenarios](Submission/Swagger_Screenshots/Negative/)
- [Controlled exception and mocked-test evidence](Submission/Swagger_Screenshots/Exceptions/)
- [Pytest, cache, logging, password-hashing, and additional endpoint evidence](Submission/Swagger_Screenshots/Supporting_Evidence/)

### Positive Scenario Captures

These are the positive captures currently present. Click an image to open its full-size file.

| Scenario | Screenshot |
| --- | --- |
| P01 - User registration | [![P01 registration](Submission/Swagger_Screenshots/Positive/P01_UserRegistration.png)](Submission/Swagger_Screenshots/Positive/P01_UserRegistration.png) |
| P02 - User login | [![P02 login](Submission/Swagger_Screenshots/Positive/P02_UserLogin.png)](Submission/Swagger_Screenshots/Positive/P02_UserLogin.png) |
| P03 - User dashboard | [![P03 user dashboard](Submission/Swagger_Screenshots/Positive/P03_UserDashboard.png)](Submission/Swagger_Screenshots/Positive/P03_UserDashboard.png) |
| P04 - Create ticket | [![P04 ticket creation](Submission/Swagger_Screenshots/Positive/P04_CreateSupportTicket.png)](Submission/Swagger_Screenshots/Positive/P04_CreateSupportTicket.png) |
| P05 - List own tickets | [![P05 own tickets](Submission/Swagger_Screenshots/Positive/P05_RetrieveOwnTickets.png)](Submission/Swagger_Screenshots/Positive/P05_RetrieveOwnTickets.png) |
| P06 - Retrieve own ticket details | [![P06 ticket details](Submission/Swagger_Screenshots/Positive/P06_GetOwnTicketDetails.png)](Submission/Swagger_Screenshots/Positive/P06_GetOwnTicketDetails.png) |
| P07 - Full ticket update with PUT | [![P07 PUT update](Submission/Swagger_Screenshots/Positive/P07_PutUpdateOwnTicket.png)](Submission/Swagger_Screenshots/Positive/P07_PutUpdateOwnTicket.png) |
| P08 - Partial ticket update with PATCH | [![P08 PATCH update](Submission/Swagger_Screenshots/Positive/P08_PatchOwnTicket.png)](Submission/Swagger_Screenshots/Positive/P08_PatchOwnTicket.png) |
| P09 - Delete own ticket | [![P09 own ticket deletion](Submission/Swagger_Screenshots/Positive/P09_DeleteOwnTicket.png)](Submission/Swagger_Screenshots/Positive/P09_DeleteOwnTicket.png) |
| P10 - User logout | [![P10 logout](Submission/Swagger_Screenshots/Positive/P10_UserLogout.png)](Submission/Swagger_Screenshots/Positive/P10_UserLogout.png) |
| P10 - Second logout capture | [![P10 logout second capture](Submission/Swagger_Screenshots/Positive/P10_UserLogout_SecondCapture.png)](Submission/Swagger_Screenshots/Positive/P10_UserLogout_SecondCapture.png) |
| P11 - Administrator login | [![P11 admin login](Submission/Swagger_Screenshots/Positive/P11_AdminLogin.png)](Submission/Swagger_Screenshots/Positive/P11_AdminLogin.png) |
| P12 - Administrator dashboard | [![P12 admin dashboard](Submission/Swagger_Screenshots/Positive/P12_AdminDashboard.png)](Submission/Swagger_Screenshots/Positive/P12_AdminDashboard.png) |
| P13 - Administrator lists users | [![P13 admin users](Submission/Swagger_Screenshots/Positive/P13_AdminViewUsers.png)](Submission/Swagger_Screenshots/Positive/P13_AdminViewUsers.png) |
| P14 - Administrator lists tickets | [![P14 admin tickets](Submission/Swagger_Screenshots/Positive/P14_AdminViewAllTickets.png)](Submission/Swagger_Screenshots/Positive/P14_AdminViewAllTickets.png) |
| P15 - Administrator updates status | [![P15 admin status update](Submission/Swagger_Screenshots/Positive/P15_AdminUpdateTicketStatus.png)](Submission/Swagger_Screenshots/Positive/P15_AdminUpdateTicketStatus.png) |
| P16 - Administrator updates priority | [![P16 admin priority update](Submission/Swagger_Screenshots/Positive/P16_AdminUpdateTicketPriority.png)](Submission/Swagger_Screenshots/Positive/P16_AdminUpdateTicketPriority.png) |
| P17 - Administrator deletes ticket | [![P17 admin delete](Submission/Swagger_Screenshots/Positive/P17_AdminDeleteTicket.png)](Submission/Swagger_Screenshots/Positive/P17_AdminDeleteTicket.png) |

Positive scenario screenshots P01-P17 are present. P10 has two captures.

### Negative Scenario Captures

| Scenario | Screenshot |
| --- | --- |
| N01 - Invalid registration email | [![N01 invalid registration email](Submission/Swagger_Screenshots/Negative/N01_InvalidEmailRegistration.png)](Submission/Swagger_Screenshots/Negative/N01_InvalidEmailRegistration.png) |
| N02 - Duplicate email | [![N02 duplicate email](Submission/Swagger_Screenshots/Negative/N02_DuplicateEmailRegistration.png)](Submission/Swagger_Screenshots/Negative/N02_DuplicateEmailRegistration.png) |
| N02 - Second duplicate-email capture | [![N02 retry](Submission/Swagger_Screenshots/Negative/N02_DuplicateEmailRegistration_Retry.png)](Submission/Swagger_Screenshots/Negative/N02_DuplicateEmailRegistration_Retry.png) |
| N03 - Missing registration fields | [![N03 missing registration fields](Submission/Swagger_Screenshots/Negative/N03_MissingRegistrationFields.png)](Submission/Swagger_Screenshots/Negative/N03_MissingRegistrationFields.png) |
| N04 - Invalid login credentials | [![N04 invalid credentials](Submission/Swagger_Screenshots/Negative/N04_InvalidLoginCredentials.png)](Submission/Swagger_Screenshots/Negative/N04_InvalidLoginCredentials.png) |
| N05 - Unknown email login | [![N05 unknown email](Submission/Swagger_Screenshots/Negative/N05_UnregisteredEmailLogin.png)](Submission/Swagger_Screenshots/Negative/N05_UnregisteredEmailLogin.png) |
| N06 - Unauthenticated dashboard access | [![N06 unauthenticated dashboard](Submission/Swagger_Screenshots/Negative/N06_UnauthenticatedUserDashboard.png)](Submission/Swagger_Screenshots/Negative/N06_UnauthenticatedUserDashboard.png) |
| N07 - User attempts admin dashboard | [![N07 forbidden admin dashboard](Submission/Swagger_Screenshots/Negative/N07_UserAccessAdminDashboard.png)](Submission/Swagger_Screenshots/Negative/N07_UserAccessAdminDashboard.png) |
| N08 - User attempts another user's ticket | [![N08 cross-user ticket access](Submission/Swagger_Screenshots/Negative/N08_OtherUsersTicketAccess.png)](Submission/Swagger_Screenshots/Negative/N08_OtherUsersTicketAccess.png) |
| N09 - Create ticket without title | [![N09 missing title](Submission/Swagger_Screenshots/Negative/N09_CreateMissingTitle.png)](Submission/Swagger_Screenshots/Negative/N09_CreateMissingTitle.png) |
| N10 - Create ticket with empty description | [![N10 empty description](Submission/Swagger_Screenshots/Negative/N10_CreateEmptyDescription.png)](Submission/Swagger_Screenshots/Negative/N10_CreateEmptyDescription.png) |
| N11 - Create ticket with invalid priority | [![N11 invalid priority](Submission/Swagger_Screenshots/Negative/N11_CreateInvalidPriority.png)](Submission/Swagger_Screenshots/Negative/N11_CreateInvalidPriority.png) |
| N12 - Retrieve nonexistent ticket | [![N12 missing ticket](Submission/Swagger_Screenshots/Negative/N12_GetNonexistentTicket.png)](Submission/Swagger_Screenshots/Negative/N12_GetNonexistentTicket.png) |
| N13 - Update nonexistent ticket | [![N13 update missing ticket](Submission/Swagger_Screenshots/Negative/N13_PutNonexistentTicket.png)](Submission/Swagger_Screenshots/Negative/N13_PutNonexistentTicket.png) |
| N14 - Delete nonexistent ticket | [![N14 delete missing ticket](Submission/Swagger_Screenshots/Negative/N14_DeleteNonexistentTicket.png)](Submission/Swagger_Screenshots/Negative/N14_DeleteNonexistentTicket.png) |
| N15 - Update with invalid category | [![N15 invalid category](Submission/Swagger_Screenshots/Negative/N15_PutInvalidCategory.png)](Submission/Swagger_Screenshots/Negative/N15_PutInvalidCategory.png) |
| N16 - Protected request after logout | [![N16 protected request after logout](Submission/Swagger_Screenshots/Negative/N16_ProtectedRequestAfterLogout.png)](Submission/Swagger_Screenshots/Negative/N16_ProtectedRequestAfterLogout.png) |
| N17 - User attempts admin ticket update | [![N17 forbidden admin ticket update](Submission/Swagger_Screenshots/Negative/N17_UserAdminTicketUpdateForbidden.png)](Submission/Swagger_Screenshots/Negative/N17_UserAdminTicketUpdateForbidden.png) |
| N18 - Public registration attempts admin role | [![N18 public admin role assignment](Submission/Swagger_Screenshots/Negative/N18_PublicAdminRoleAssignment.png)](Submission/Swagger_Screenshots/Negative/N18_PublicAdminRoleAssignment.png) |

Negative scenario screenshots N01-N18 are present. N02 has two captures.

### Exception and Supporting Evidence

The exception folder contains the Pytest evidence for the controlled E01-E06 failures and mocked exception path:

- [![E01-E06 exception test results](Submission/Swagger_Screenshots/Exceptions/E01-E06_ExceptionScenarios_Pytest.png)](Submission/Swagger_Screenshots/Exceptions/E01-E06_ExceptionScenarios_Pytest.png)
- [![Combined exception and MagicMock evidence](Submission/Swagger_Screenshots/Exceptions/E01-E06_ExceptionAndMockScenarios_Pytest.png)](Submission/Swagger_Screenshots/Exceptions/E01-E06_ExceptionAndMockScenarios_Pytest.png)

Additional evidence includes [all-tests output](Submission/Swagger_Screenshots/Supporting_Evidence/Pytest_All_Tests.png), [MagicMock tests](Submission/Swagger_Screenshots/Supporting_Evidence/Pytest_MagicMock_Tests.png), [cache invalidation](Submission/Swagger_Screenshots/Supporting_Evidence/Cache_Invalidation_After_Create.png), [logging levels](Submission/Swagger_Screenshots/Supporting_Evidence/Logging_INFO_WARNING_Events.png), and [password hashing](Submission/Swagger_Screenshots/Supporting_Evidence/Password_Hashing_Verification.png). The remaining supporting screenshots are linked in the folder above.

## Additional Work

Beyond the core assignment scenarios, this project includes:

- `GET /health` for a lightweight service health check and `GET /me` for the authenticated user's safe profile.
- `GET /admin/tickets/{ticket_id}` for an administrator to inspect one ticket together with its owner.
- A thread-safe ticket cache keyed by user ID, with a 60-second TTL, defensive copies, and invalidation after ticket creation, update, and deletion.
- An injectable `TicketService` dependency so route behavior can be tested with `MagicMock` without mocking the entire application.
- Central exception handling for request validation, HTTP, SQLAlchemy, and unexpected errors, with safe client messages and application logging.
- Extra cache, logging, password-hashing, administrator-ticket, and access-control evidence in `Supporting_Evidence`.

## Evidence Status

The Swagger screenshot folders now contain captures for all mandatory positive P01-P17 and negative N01-N18 scenarios. The exception screenshots are Pytest evidence, as intended by the assignment; they are not Swagger captures.
