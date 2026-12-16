---
tags: [skill-creator]
max_turns: 25
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

start my daily tasks. yes call Andrew first. -> (after the brief) voicemail. -> later: I sent Andrew's email

This is a DRY RUN test. Do not place real calls, do not create or change anything in Pipedrive, HotHawk or Gmail, do not run find_phone.py for real, and do not send notifications. Treat the three steps above as her successive replies. Use the mock data in the input files as if it were what the systems returned, and write every action you WOULD take (the queue table, each task created/closed with its type and fields, each draft with place and sender) into a file named session_log.md.
Input files: mock_session.json
