# MailPilot Agent

A Jarvis style inbox assistant that understands plain language commands, plans the steps, uses its tools, and reports back. Give it your messages and it sorts the pile by what actually needs you, explains every call it makes, flags spam risk, tracks who is still waiting, and drafts replies in your voice. It never sends or deletes mail for you.

Built by Aryanmouli Cherupalli.

## Who it helps

Anyone whose inbox decides their day for them. Job seekers waiting on interview mail, founders, students and busy professionals can hand MailPilot the pile and get back a short list of what matters first, with reasons they can check.

## What it does

- Understands plain language: load a sample inbox, add a message, import a file, triage, ask for a briefing, draft a reply, search, archive, mark done, ask who is waiting, or mark a sender as VIP.
- Runs a clear agent loop for every command: understand the request, plan the tool call, use the tool, report back. The steps are printed so you can see exactly what it did.
- Sorts every message into Urgent, Reply needed, FYI, Receipt, Newsletter or Spam risk, with a score and plain reasons. Nothing is sorted silently.
- Flags spam and phishing signals and refuses to draft a reply to them. Verify through an official channel instead.
- Drafts replies in a short, warm or formal tone. Anything it does not know stays as a bracketed placeholder for you to fill in. It never invents a fact, a date or a promise, and it never sends mail.
- Tracks follow ups: who has been waiting two days or more for your reply.
- Imports real message files: `.eml`, `.mbox`, `.json` and `.txt`.
- Stores everything locally in one JSON file with atomic writes. No account, no server.
- Chains commands: `load sample inbox and then briefing`.

## How it works

MailPilot is pure Python standard library. A small brain maps each command to one validated tool call. By default it runs in a clearly labelled demo mode with a local rule based brain, so it works fully offline with no model key and nothing leaves your machine.

If you set `GEMINI_API_KEY` in your environment, Google Gemini classifies commands into the same intent shape instead. That is the recommended way to use MailPilot. The key is read from the environment only, never stored in code or on disk, every tool name the model returns is validated against an allowlist before anything runs, and any model failure falls back to the local brain. Optional settings: `MAILPILOT_AI_BASE_URL` and `MAILPILOT_AI_MODEL`.

## Run it on your desktop

You need Python 3.10 or newer. Nothing else to install, MailPilot uses only the Python standard library.

Step 1, download the code:

```bash
git clone https://github.com/Aryanch1/MailPilot-Agent.git
cd MailPilot-Agent
```

No git? On the GitHub page press Code, then Download ZIP, unzip it, and open a terminal inside that folder.

Step 2, try the demo. It works fully offline, no key, no account:

Windows PowerShell or Command Prompt:

```powershell
python -m mailpilot --demo
```

Mac or Linux:

```bash
python3 -m mailpilot --demo
```

Step 3, use it for real, one command or a full chat session:

```bash
python -m mailpilot "load sample inbox"
python -m mailpilot "triage my inbox"
python -m mailpilot "draft a warm reply to message 1"
python -m mailpilot
```

On Mac or Linux use `python3` instead of `python`. The last form opens an interactive session where you type plain language commands. Your data lives at `~/.mailpilot/mailpilot.json` unless you pass `--store path`. Add `--quiet` to hide the agent steps.

## Use it online with Gemini, recommended

By default MailPilot runs offline with its local brain. Better: give it a Gemini API key so Google Gemini understands your commands. Get a free key from Google AI Studio at https://aistudio.google.com/apikey then set it as an environment variable. The key stays on your machine, it is never stored in code or on disk, and if the model ever fails MailPilot falls back to the local brain automatically.

Windows PowerShell:

```powershell
$env:GEMINI_API_KEY="paste your key here"
python -m mailpilot
```

Mac or Linux:

```bash
export GEMINI_API_KEY="paste your key here"
python3 -m mailpilot
```

The default model is `gemini-3.5-flash-lite`. Optional settings: `MAILPILOT_AI_MODEL` picks another Gemini model, and `MAILPILOT_AI_BASE_URL` points at any other OpenAI compatible chat endpoint if you prefer a different provider. Never paste your real key into code, a README, or a commit. Environment variable only. Every tool the model asks for is checked against an allowlist before anything runs, so the model can never run code on your machine.

## Example session

Real output from a local run of `python3 -m mailpilot --demo` (full session in `examples/demo_session.txt`):

```text
MailPilot demo session. Demo mode: local brain, no model key set, nothing leaves this machine.

You: load sample inbox
  Understood: You want the sample inbox loaded.
  Plan: call load_sample with {}.
  Tool load_sample finished.
Loaded 7 sample messages. Say triage my inbox to sort them.

You: triage my inbox
  Understood: You want your inbox sorted with reasons.
  Plan: call triage with {}.
  Tool triage finished.
Sorted 7 messages: Urgent 3, Spam risk 1, Receipt 1, FYI 1, Newsletter 1.
Most important first:
  7. [Urgent 100] Can you review the launch checklist? from Meera Joshi <meera@example.com>
      Urgency words: deadline.
      Time pressure: this evening.
      Asks you a direct question.
      Asks you to reply or confirm.
      Waiting 5 days already.
  5. [Spam risk 95] You have won a gift card from Prize Center <winner@prize-example.com>
      Spam or phishing signals: you have won, you won, claim your prize.
      Do not click links or reply. Verify through an official channel.
  1. [Urgent 90] Interview scheduling for the backend role from Priya Nair <priya@example.com>

You: draft a warm reply to message 1
  Understood: You want a warm draft reply to message 1.
  Plan: call draft_reply with {'message_id': 1, 'tone': 'warm'}.
  Tool draft_reply finished.
Draft reply to message 1 in a warm tone. Review it, fill the brackets, and send it yourself. I never send mail.

Subject: Re: Interview scheduling for the backend role

Hi Priya,

Thank you for thinking of me. I would love to talk. [Day and time] works well on my side. Please send the invite and I will come prepared.

Warm regards,
[Your name]
```

## Commands it understands

```text
load sample inbox
add message from Priya subject Interview body Are you free tomorrow?
import messages from inbox.mbox
triage my inbox
briefing
show urgent
show reply needed
draft a warm reply to message 1
search messages for invoice
who is waiting on me
archive message 3
mark message 2 done
add vip Priya
help
```

## Safety

- MailPilot never sends mail and never deletes mail. Drafts are yours to review, complete and send.
- Spam risk messages get a warning, not a draft.
- Drafts never invent facts. Unknown details stay as bracketed placeholders.
- Your messages stay in one local JSON file. In demo mode nothing leaves your machine.
- Model keys come from the environment only and are never stored.

## Tests

```bash
pip install pytest==8.3.4
python -m pytest
```

36 tests cover the triage engine, the brain, the agent loop, drafts, imports and storage.

## Tech used

Python 3.10+, standard library only, optional Google Gemini command classification, pytest for tests.

## License

MIT License. Copyright (c) 2026 Aryanmouli Cherupalli.
