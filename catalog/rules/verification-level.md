# A lower gate does not close the next level

Applies to every directory. A passing check names its level. Unit, integration, and system or target are different claims. A green result at a lower level does not close a higher one.

Required:

- The assertion reads the value the consumer uses. A log or status the producer wrote for itself is not that value.
- A unit test that replaces the neighbor with a fake does not close integration. An integration run that never executes the real wiring does not close a system or target run.
- One decision still has one body. A test that stays green while a second copy of the same decision exists is a failing test, even when both copies currently agree.
- Name the gate that passed and the run that failed. Do not record the lower gate as the result of the higher run.
- A host unit or integration result is not target evidence.

The steps for writing the three levels are in the `dynamic-check` skill.

```text
Good: the unit test asserts pwm_apply stays at 0 while the fault is latched.
      Integration asserts the consumer reads that same duty. The system run is not-run,
      and the record says so.
Bad: the module test checks its own status flag and the record says the feature passed.
      The consumer still reads a second copy of the decision.
Bad: host tests are green, recorded as the target run.
```
