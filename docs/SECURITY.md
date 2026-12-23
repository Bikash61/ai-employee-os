# Security

How Agency OS protects accounts, client data and spending. Report a problem by pausing all agents in Settings first.

- **People:** hashed passwords (Argon2), revocable server-side sessions, lockout after five failures, and protection
  against forged requests. Founders see everything. Managers and viewers see one department and named clients.
- **Clients:** an agent needs explicit access to a client. Results cannot flow between clients through dependencies. The
  database itself refuses a task that pairs one client with another's project.
- **Agents:** a model's reply can only create work for that agent's team or submit a result. This release has no tools
  that send, spend, sign or deploy, so approval cannot be bypassed.
- **Prompt injection:** source material is marked as data and cannot close its own container. That lowers the risk but
  cannot remove it. The real protection is that authority is enforced in code, whatever the model says.
- **Audit:** changes and decisions are logged in the same transaction. A database trigger blocks edits and deletion.

## Keys and passwords

- API keys and the database password live in `backend/.env`. Setup limits that file to your Windows account, and Git ignores it.
- The website can only learn whether a key is set, never its value.
- To replace a key, run `Add-Key.cmd`. If a key leaks, revoke it on the provider's website first.
- The app listens on this computer only (127.0.0.1). Before putting it online, serve it over HTTPS and set `COOKIE_SECURE=true`.

## Not done yet

An outside security review, two-step sign-in, data retention rules and automatic backups.

## Risks

| Risk | Response |
| --- | --- |
| **Confident but wrong work.** 200 agents can produce more than people can check. | Review is the default for new tasks. Start with one or two departments and widen only where ratings stay high. |
| **Cost growth through delegation.** One task can become dozens. | Five levels, ten subtasks each, one round of delegation per task, token limits per agent and company. Limits are checked before a run starts, so runs already in progress can overshoot slightly. |
| **Outreach law and platform rules.** The Spam Act 2003 requires consent, sender identification and an unsubscribe option. LinkedIn restricts automated messaging. | Outreach agents only write drafts, and always need review. Get legal advice before phase 4 sends anything. |
| **Privacy.** Prospect and client data goes to a model provider. | Check the provider's data terms and your Privacy Act obligations before loading real client data. |
| **Scale of the brief.** It describes several products. | Ship one phase at a time, each usable by itself. |
