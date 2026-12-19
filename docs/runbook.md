# Reviewing a renewal alert

**For the customer success manager** · Synthetic demonstration · September 14, 2026

## Before you act

1. Select the account. Check the renewal date, ARR and the two seven-day totals. The queue flags declines of at least 40% within 45 days of renewal. ARR under review measures the value of the accounts being checked. It says nothing about how much revenue will be lost.
2. Select **Run investigation**. Check the recommendation and its owner and due date. Open the Usage, CRM, Support and History links to see what the investigation actually read. Open the cited playbook to check the guidance.
3. Compare the signals. A spike in authentication errors after a rotation warrants a technical check. A current campaign pause with few errors calls for a later usage check. If a note has expired, records disagree or data is missing, ask the owner for confirmation. Never treat a note as permission to send anything.

## Decide

- **Approve task** records one internal task and the review decision. Verify the owner, date, contact preference and Slack preview first. The demo leaves notifications off. The customer draft stays local even after approval.
- **Edit** adds a vetted instruction to the proposed task. Select **Apply edit**, check the revised preview, then approve or reject. Leave the task unapproved if the proposed owner or action is wrong.
- **Reject** records your decision without creating a task. If one is already open, follow it instead of starting another. Never request passwords, API keys or tokens.

## Recover

| What you see | What to do |
| --- | --- |
| Evidence changed | Refresh, inspect the new record and run again. An older approval cannot proceed. |
| Unknown cause, conflicting records or incomplete data | Ask the owner whether the change was planned. Request the missing dates or counts internally. Keep customer contact on hold. |
| Tool failure or timeout | Review sources manually. Retry once after checking the selected mode. If the failure continues, ask the technical owner to check the provider and local database. |
| Slack failed | The task was saved first. Check the existing task before arranging any manual notification. |
| Restore the original scenarios | Open workspace settings, choose **Reset demo data** and confirm. This clears demo edits, investigations, events and tasks across all demo accounts. |

Keep real customer records out of this demonstration. Escalate suspected disclosure or an unexpected external message to the technical owner immediately.
