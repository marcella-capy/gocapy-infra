---
type: llm
focus: trace
weight: 1
---

After "voicemail", the new call task gets a note, done = true and the Outcome field set to 201 (Left voicemail) in the same update. The task type is not changed to voicemail / call_logged / unanswered_call. No 7-day call task is created at this point.
