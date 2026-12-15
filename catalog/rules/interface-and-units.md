# Interfaces, units, and time base

Applies to every directory. A public header is a contract. When the contract changes, update the callers in the same change.

The contract states four things: who allocates and frees each buffer; which one error return this module uses; which time base time is counted in; the unit of each physical quantity.

Required:

- One module, one error policy. Pick a return code, errno, or a status enum. Do not mix them in the same module.
- Put the unit of a physical quantity in the name or the type, for example `speed_mps` or `timeout_ms`. Do not leave a bare numeric timeout whose unit cannot be read.
- Keep variants of one feature behind one switch or one configuration. Do not copy the same `#ifdef` through the logic.
- AUTOSAR Classic configuration is this rule as applied to BSW. MemMap and configuration-structure detail live in the `autosar-classic` profile, not here.

```c
/* good: the unit is in the name, and the caller owns the buffer */
int32_t speed_mps(const struct wheel *wheel);
Std_ReturnType Can_Write(uint8 hth, const Can_PduType *pdu);

/* bad: a bare timeout; milliseconds and ticks are both possible */
void wait_ready(void)
{
    while (!ready && ++n < 1000)
        ;
}

/* bad: the same switch is copied into two blocks */
#ifdef FEATURE_X
    output_a();
#endif
#ifdef FEATURE_X
    log_a();
#endif
```

Fold the variant into one place: read the configuration, or one function that then chooses the output and the log. Two `#ifdef` blocks will later be updated as only one of them.
