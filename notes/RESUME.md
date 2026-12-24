# Resume notes

Last updated: 2026-12-25

## Done
- Signals, engine, phrase-matching baseline, 28 labelled calls (12 dev, 16 held-out)
- Benchmark (`phonerakho.bench`) and line-by-line replay (`phonerakho.replay`)
- Sarvam clients: Prism, Bulbul v4 Flash, voice save and clone, live speech-to-text
- 27 tests pass. They use fake servers: nothing has run against the real Sarvam API yet.

## Next
1. Put the key in `.env`, run `phonerakho.check`
2. Run the benchmark with `--source prism` on dev, fix question wording, then score held-out once
3. Browser page: microphone in, live transcript, alert level, spoken step-in with a cloned voice
4. Family alert when it steps in
5. "Try to scam it" page, where a person plays the caller
6. Harder calls: the caller changes wording after each block. More genuine calls too.
7. Demo video, final README, submit by the night of Dec 29 (cutoff 12 AM IST Dec 30)

## Decisions
- Room microphone, not phone-call access: works on any call app, but gives no speaker labels
- A heard signal stays heard, because these calls can run for hours
- "Visit the branch" lowers suspicion only until a harmful signal appears
