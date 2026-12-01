# Contributing to izgiv

izgiv is intentionally small. The hardest part of contributing is usually
*not* adding things.

## Ground rules

1. **Standard library only.** A pull request that adds a dependency will be
   closed unless it removes more complexity than it adds.
2. **One module, one job.** No new module unless the feature genuinely doesn't
   fit an existing one.
3. **Bounded everything.** Any loop you add needs a budget: steps, time, calls
   or size. No unbounded retries or context growth.
4. **Outbound stays a human decision.** Never make sending the default.
5. **Tests that run without secrets.** Add your check to `selftest` in
   `izgiv.py`, or extend the demo. If it needs a live key, it isn't a test.

## Workflow

```bash
python3 izgiv.py selftest     # must stay all-PASS
python3 izgiv.py demo         # must stay: 2 messages, 2 drafts, 1 approved
python3 izgiv.py doctor       # sanity-check your environment output
```

Include the before/after output of `selftest` in your pull request. A change
that can't demonstrate behaviour isn't finished.

## Adding a tool

Tools live in `harness/tools.py`:

```python
@tool("my_tool", "one line describing it", {"arg": ("str", True, "what it is")})
def _my_tool(cfg, arg):
    return "result string"
```

Then:

- keep output under a few thousand characters or the loop's context will grow
- raise `ValueError` for bad input and `RuntimeError` for refused operations
- mark it `danger=True` if it can send, spend or execute
- add a check to `selftest`

## Reporting bugs

Include the `selftest` output, the exact command, and the trace from
`izgiv.py ask ...` if it's loop-related. A trace is worth more than a paragraph.

## Credit

By contributing you agree your work is released under the MIT license, and that
authorship of the project remains with Aryan Raj Maurya.
