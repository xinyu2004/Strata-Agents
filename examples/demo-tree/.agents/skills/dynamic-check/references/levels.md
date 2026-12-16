# Verification levels

A passing command names one level. That result does not close the levels above it. The rule is `verification-level`.

The assertion reads the value the consumer uses. A status the producer stored for its own log is not that value.

## Unit

One module. Neighbors are fakes at the boundary the module already publishes.

- The check must be able to fail on the code from before the change.
- The fake returns the neighbor's contract, not a nicer version of it.
- Assert the published output, the error the caller sees, and the decision body. A second copy of the same decision is a failure.

## Integration

Two or more real modules, wired the way the product wires them. Fakes stop at the outside of that group.

- The consumer calls the producer. The assertion reads the consumer's input, or the output the consumer computes from it.
- A test that only constructs both objects and never makes the real call is still a unit test.
- Shared time base, units, and buffer owner are the contract from `interface-and-units`. A mismatch here is a failure even when each module's unit tests pass.

## System or target

The run the product actually does: the same entry the vehicle, the rig, or the host system uses.

- Record it on its own row. A host unit or integration result stays on the host row.
- No target log means this level is `not-run`.
- If a reference and the implementation both exist, they see the same samples. Do not compare a summary from one against a trace from the other.

## What to write

```text
Level: unit / integration / system-or-target
Consumer value asserted:
Command:
Result: pass / fail / not-run
Does not close:
```

`Does not close` names the higher level this run did not execute.
