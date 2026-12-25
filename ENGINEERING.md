# Engineering notes on the portfolio projects

These two projects demonstrate different deployment models. The invoice portal executes application code on distributed Next.js functions. The reconciliation demo runs as a static client, with a dataset produced by the same Python matcher used in the local integration tool.

## 1. Padmavathi Constructions · a serverless invoice workspace

[Source and implementation guide](https://github.com/Theja27153/padmavathi-constructions)

### Why the original state model failed

The prototype held sessions, worker edits, and invoices in JavaScript process memory. A request to create an invoice could reach a different function instance from a request to view it. Server restarts and deployments could also discard the entire state. Sharing a mutable set of demo accounts created a second problem, because two visitors could affect one another's workspace.

### Architecture

```text
Visitor browser
  |                           ^
  | request                   | Set-Cookie + response
  v                           |
Next.js route handler --------+
  |-- validate inputs and recalculate totals
  |-- read/write authenticated encrypted session cookie
  `-- read immutable sample fixtures

Next.js server component
  |-- decrypt and validate session cookie
  `-- render session state with immutable sample fixtures
```

The demo keeps a bounded workspace in an authenticated AES-256-GCM cookie. The server encrypts and authenticates the payload with a deployment secret and a fresh random IV. Any instance that has the same secret can recover the session independently. The cookie is HTTP-only, Secure in production, marked SameSite=Lax, and expires after eight hours. Invalid or oversized tokens are rejected. The server derives invoice visibility from the session and recalculates monetary totals from validated line items.

The model removes the need for shared mutable server state and an external database. It is designed for short, isolated evaluation sessions with synthetic records. Public routes use Next.js static rendering where possible. The source logo was resized to suit its maximum rendered dimensions, reducing the asset from 891,583 bytes to 23,493 bytes (97.4%).

### Trade-offs and migration path

| Concern | Current demo choice | Production migration |
| --- | --- | --- |
| Persistence | Bounded encrypted browser session | PostgreSQL with versioned migrations and per-worker records |
| Identity | Public example identities and guest session | Identity provider, password hashing or federated authentication, role-based authorization |
| Concurrency | A session cookie represents the latest returned state | Transactions, idempotency keys and optimistic concurrency control |
| Invoicing | Server-side calculations and printable sample invoices | Immutable ledger, audit history and region-specific accounting requirements |
| User data | Illustrative data and demo-only submissions | Data classification, retention policies, secure upload handling and consent |

The local checks include linting, 16 unit tests for invoice validation and encryption, the production build, and a dependency vulnerability audit. At viewport widths of 375, 768 and 1,280 pixels, browser checks confirmed that the navigation stays available and the document has no horizontal overflow. The cross-instance smoke test uses two independent Next.js servers with the same key to verify that an invoice created on one is visible on the other, while a separate guest session remains isolated.

## 2. Bellhaven CRM Ownership Sync · reviewable reconciliation

[Source and implementation guide](https://github.com/Theja27153/bellhaven-sync)

### Match before proposing, review before writing

CRM identities cannot be matched reliably by names alone. A normalized street address, locality and ZIP code provide stronger matching evidence, and duplicate records require deterministic ranking. Ownership-change proposals also depend on financial state. For example, an account with outstanding receivables may require a new relationship rather than an in-place parent change.

```text
Operator directory --> Normalize locations --+
                                              v
CRM records ------------------> Deterministic reconciliation
                                              |
                                    Proposals and evidence
                                              |
                                      SQLite review ledger
                                              |
                                       Human decision
                                        /            \
                                    Approve         Reject
                                       |               |
                               Revalidate CRM          |
                                       |               |
                            Apply documented changes   |
                                       |               |
                                       +----> Record decision
```

The loopback-only tool uses a trusted-host allowlist, same-origin request checks and a random CSRF form token. It keeps review state and partial-write progress in SQLite. A proposal is claimed before application, and reconciliation checks incomplete or repeated pagination instead of silently trusting a truncated dataset. An interrupted approval remains pending for resumption, and a partially applied proposal cannot be rejected as though nothing had changed.

### A safe way to demonstrate the workflow publicly

The public client consumes a deterministic synthetic dataset produced by the actual Python reconciliation code. Visitors can inspect evidence and make simulated review decisions in their browser. No CRM credential, contact record, network write endpoint, or local review database is shipped in the published artifact. The real CLI and FastAPI review tool remain available locally for authorized integrations.

A GitHub Actions pipeline regenerates the synthetic fixture, compares it with the tracked output, and runs 37 offline tests. The live demo on AWS Amplify serves the prebuilt demo directory. Relative asset paths keep the project portable across subdirectory hosting. The published demo contains approximately 58 KB of HTML, JavaScript, CSS and generated JSON before transfer compression, and requires no backend runtime.

### Trade-offs and migration path

A multi-user production reviewer would need authenticated roles, a durable shared database, bounded retries and a verified service-level contract for CRM idempotency. Operational monitoring should measure match coverage, rejected proposals, unresolved writes, pagination failures and the age of pending work. The portfolio deployment demonstrates the reconciliation and approval model without performing external writes.

## Technical references

- [Next.js backends for frontends and function limitations](https://nextjs.org/docs/app/guides/backend-for-frontend)
- [Next.js on AWS Amplify](https://docs.aws.amazon.com/amplify/latest/userguide/ssr-amplify-support.html)
- [Prebuilt deployments on AWS Amplify](https://docs.aws.amazon.com/amplify/latest/userguide/manual-deploys.html)
