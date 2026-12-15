# BSP, MCAL, and HAL

Applies to C under `bsp/`, `mcal/`, and `hal/`. This profile also follows `misra-posture`. Resource lifetime follows safe C: finish allocation during initialization, and no malloc after initialization.

Required:

- Read and write registers through an accessor or a generated register header. Do not scatter raw addresses through driver logic.
- An interrupt service routine holds no policy. It clears a flag, moves a buffer that is already allocated, or sets an event.
- Use fixed-width integers (`stdint.h`). Loops have an upper bound. Do not recurse on a runtime path.
- Check return values. Send the error to the caller. Do not swallow it in the lower layer.
- After initialization, do not allocate and do not free. Prepare the buffers at initialization, and name the owner in the interface contract.

```c
/* good: the address sits behind an accessor; no malloc after initialization */
uint32_t uart_read_lsr(uintptr_t base)
{
    return mmio_read32(base + UART_LSR);
}

void uart_isr(struct uart_port *port)
{
    port->events |= uart_read_lsr(port->base);
}

/* bad: allocate on the runtime path, and put policy in the interrupt */
void uart_isr(struct uart_port *port)
{
    uint8_t *buf = malloc(64);
    if (app_wants_diag())
        log_flush(buf);
    free(buf);
}
```
