# Layering and dependency direction

Applies to every directory. This rule covers which way a dependency points. It does not cover how a function is written inside.

A dependency points only toward a layer closer to the hardware or closer to a base service. An upper layer may call an interface the lower layer has already published. A lower layer does not call back into upper-layer policy, and it does not grow a branch for one caller.

Two reference stacks:

- Linux: user space → system call → subsystem → driver → bus. A driver uses the subsystem's public API. It does not call another subsystem's internal symbols.
- AUTOSAR Classic: Application → RTE → Services → ECU Abstraction → MCAL. MCAL does not read application calibration. A service does not contain one SWC's policy.

Required:

- Cross a layer only through functions, macros, and types in a public header.
- An implementation behind a stable boundary may be replaced. Callers depend on the boundary, not on file layout or static variables.
- Do not put policy in an interrupt. Leave policy in a thread or task. The interrupt reports an event or fills a buffer that is already prepared.
- When a lower layer needs an upper-layer header to finish its work, pass the data down as a parameter. Do not reverse the dependency.

```c
/* good: the driver only registers with the subsystem; policy stays out of probe */
int foo_probe(struct platform_device *pdev)
{
    return subsystem_register(&foo_ops, dev_get_platdata(&pdev->dev));
}

/* bad: MCAL reads an application global to save a parameter */
uint16 Adc_ReadChannel(uint8 ch)
{
    return App_LastCommand.channel == ch ? raw : 0;
}
```
