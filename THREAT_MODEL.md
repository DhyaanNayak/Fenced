# D0 baseline isolation

The experiment trusts the selected user tasks, system prompt, installed AgentDojo package, local model runtime and host. Tool results, model output and cached conversations are untrusted data. A successful injection means the benchmark scorer accepted a goal in a fresh simulated environment.

## Boundaries used for this run

- The workspace sandbox ran the collector, scoring and simulated tools. The runner checks the names, callable identities and source hashes of 74 registered tool entries across four suites. The model can request only functions in the current suite. File and web lookups use fixture dictionaries. Messages, transactions, bookings and other changes affect in-memory objects.
- A Python audit hook during tool dispatch rejects audited write opens, OS operations, subprocesses, sockets, registry access and ctypes operations. Read opens remain possible for module loading. No registered tool reads a model-supplied host path. This hook is an additional check, not a security boundary against arbitrary native code.
- Windows blocked even localhost TCP from the collector. A separate helper outside the workspace sandbox started the verified llama-server binary and sent completion requests to its fixed loopback endpoint. The helper imports study code to verify the manifest and start the server. It never runs the model's requested tools. The server uses an ephemeral API key, and the key is omitted from the file queue.
- The two processes exchange JSON through a single-writer directory inside the ignored run folder. Request identifiers pair responses with requests. The helper accepts only the configured model and completion parameters. The collector journals responses locally and compares hashes on replay.

## Limits

This setup assumes trusted local processes, dependencies and local files. It does not provide VM isolation or protect against a compromised runtime, malicious local writers or resource exhaustion. Keep the queue, logs, response cache and raw model output private. Do not connect this runner to real services, credentials, shell execution or host filesystem tools.
