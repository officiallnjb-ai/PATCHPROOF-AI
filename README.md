# PATCHPROOF AI

**Don't just generate code. Prove it works.**

PATCHPROOF AI investigates software bugs, proposes code fixes,
generates regression tests, and verifies fixes using test evidence.

## Verification outcomes
- PASS: required tests passed.
- FAIL: one or more required tests failed.
- UNVERIFIED: the fix could not be reliably tested.

## Core principles
- Never report a fix as successful without test evidence.
- Keep execution of untrusted code isolated from the application server.
- Make verification results explainable and reproducible.
