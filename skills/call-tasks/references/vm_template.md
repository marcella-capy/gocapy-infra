# Voicemail follow-up email (approved template)

Change only the two sentences in the second paragraph (the reason and the capability line)
and the product word in the question. Everything else stays as written.

## Text

```
Hi {First},

I tried calling earlier today to introduce myself and left you a voicemail. My name is Marcella, and I'm new to the sales team at {Principal}.

{Reason} {Capability line}

Do you have any immediate need for {product}, or should I check back in January or February?

Best regards,
Marcella Lobo
{rest of the principal signature}
```

- `{Reason}` - why this person, in one sentence. Example: "I understand you're leading
  product sourcing at Anduril, and I wanted to introduce General Foundry."
- `{Capability line}` and `{product}` - from `principals.md`. General Foundry: "With six
  unique casting processes and in-house engineering services, we are well positioned to
  support new turnkey castings." / "castings". Tech-Max product: "large machined parts".
- "earlier today" - if the draft is written on a later day than the call, say when
  ("on Friday").
- "January or February" - keep the next two months that make sense on the day of the call.
- "Marcella Lobo" is bold in the HTML version.

## HTML shape

```html
<p>Hi {First},<br><br></p>
<p>I tried calling earlier today to introduce myself and left you a voicemail. My name is Marcella, and I'm new to the sales team at {Principal}.<br><br></p>
<p>{Reason} {Capability line}<br><br></p>
<p>Do you have any immediate need for {product}, or should I check back in January or February?<br><br></p>
<p>Best regards,<br><strong>Marcella Lobo</strong><br>{signature line 2}<br>{signature line 3}<br>...</p>
```

Send the plain-text version alongside the HTML.

## Subject

For a first touch use a short, plain subject such as `Introduction - {Principal}`. If the
draft is a reply in an existing thread, keep that thread's subject.

## Draft fields

- `to`: `{"address": "<contact email>", "name": "<contact full name>"}`
- `bcc`: `{"address": "<Marcella's gocapy address>", "name": "Marcella Lobo"}`
- From: the principal's mailbox (`principals.md`)
- Draft only. Never send.
