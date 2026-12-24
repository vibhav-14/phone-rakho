# Phone Rakho

"Phone rakho" means "put the phone down".

Phone Rakho sits beside someone during a call, follows the conversation, and speaks up
when it turns into a "digital arrest" or bank scam. It listens to the room, so it works
for WhatsApp and Skype calls as well as normal ones.

Built for the Sarvam Year-End Hackathon 2026.

## How it decides

1. Saaras turns the room audio into text while people talk.
2. Sarvam Prism answers nine yes/no questions about the last few lines, each with a
   probability. For example: is someone claiming to be police? Is the person being told
   to keep this secret?
3. The engine combines those answers into one scam probability and picks an action:
   stay calm, watch, warn on screen, or step in out loud.

It never steps in on fewer than three signals, and one of them has to be harmful:
isolating the person, holding them on the call, or asking for money or codes.

## Set up

Needs Python 3.12 and [uv](https://docs.astral.sh/uv/).

    uv sync
    uv run pytest

Copy `.env.example` to `.env`, paste your Sarvam key into it, then check it:

    uv run python -m phonerakho.check

## Try it

Works without a key, using the phrase-matching baseline:

    uv run python -m phonerakho.replay parcel-customs
    uv run python -m phonerakho.bench --split heldout

Add `--source prism` to either command to use Sarvam Prism.

## Results so far

| Detector | Calls | Scams warned before the demand | Scams missed | Genuine calls interrupted |
|---|---|---|---|---|
| Phrase matching | dev | 4 of 6 | 0 of 6 | 1 of 6 |
| Phrase matching | held-out | 0 of 8 | 8 of 8 | 1 of 8 |
| Prism | both | not run yet | | |

Limits of these numbers:

- All 28 calls are synthetic and were written by the project, not taken from real victims.
- Several held-out scams avoid obvious phrases on purpose, which is hard on phrase matching.
- The signal rates in `signals.py` are hand-set guesses, not measured.
- The Tamil calls still need checking by a Tamil speaker.
- Tune on `dev.txt` only. `heldout.txt` is for scoring.

## Privacy and consent

- Room audio goes to Sarvam to be transcribed. Everyone in the home should agree to that.
- Only clone a voice with that person's permission.
