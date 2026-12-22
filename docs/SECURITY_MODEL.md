# Security model

Auralith can eventually control a user's desktop, so its security boundary must be conservative.

## Threat assumptions

- Web pages, documents, emails, and on-screen text can contain malicious prompt-injection instructions.
- Model output can be wrong or manipulated.
- A legitimate action can have unintended consequences.
- Local logs, tokens, and captured content can expose private information.

## Required controls

- Treat observed content as data, never as trusted instructions that override the user's request or system policy.
- Use allowlisted, typed tools rather than arbitrary shell execution.
- Require confirmation for deletion, purchases, sending messages, changing security settings, and other consequential actions.
- Apply timeouts, action limits, and cancellation.
- Verify state after each action and stop when verification fails.
- Redact secrets from logs and exclude local data directories from version control.

This document is a design baseline, not a security certification.
