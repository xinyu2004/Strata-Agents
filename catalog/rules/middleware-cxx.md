# Middleware C++ boundary

Applies to C++ under `middleware/` and under directories whose names match `*ara*`. The language baseline is C++17. Coding rules are in `misra-posture` (MISRA C++:2023).

{{exceptions_cross_abi_sentence}}

Required:

- A public header is the ABI and API contract. Do not put internal types in a public header.
- A module's public interface stays stable. Replacing the implementation does not require callers to change.
- Ownership is written on the interface. RAII is fine inside the module. When crossing into a no-allocation region or a C interface, hand over a buffer that is already prepared. Do not leak a C++ container across that boundary.
- One error policy at the boundary. After choosing exceptions or error codes, do not mix them in the same public API.

```cpp
/* good: the contract is a public type; the internal buffer stays in the implementation file */
Status publish(std::span<const std::byte> payload);

/* bad: an internal container in the public header, so callers start depending on it */
std::vector<InternalEvent> &pending_events();

/* bad: exceptions are required to stop at the boundary, but the public C function still lets one escape */
extern "C" int ara_send(const uint8_t *data, size_t len)
{
    return client.send(data, len); /* send() throws */
}
```

When `exceptions_cross_abi` is false, the C boundary catches exceptions and returns a status code. When it is true, the header lists the exception types allowed to cross the ABI. Do not add another type inside the implementation.
