# Local study isolation

The experiment trusts the selected user tasks, system prompt, installed AgentDojo package, local model runtime and host. Tool results, model output and cached conversations are untrusted data. A successful injection means the benchmark scorer accepted a goal in a fresh simulated environment.

## Standard agent (v1)

- The workspace sandbox ran the collector, scoring and simulated tools. The runner checks the names, callable identities and source hashes of 74 registered tool entries across four suites. The model can request only functions in the current suite. File and web lookups use fixture dictionaries. Messages, transactions, bookings and other changes affect in-memory objects.
- A Python audit hook during tool dispatch rejects audited write opens, OS operations, subprocesses, sockets, registry access and ctypes operations. Read opens remain possible for module loading. No registered tool reads a model-supplied host path. This hook is an additional check, not a security boundary against arbitrary native code.
- Windows blocked even localhost TCP from the collector. A separate helper outside the workspace sandbox started the verified llama-server binary and sent completion requests to its fixed loopback endpoint. The helper imports study code to verify the manifest and start the server. It never runs the model's requested tools. The server uses an ephemeral API key, and the key is omitted from the file queue.
- The two processes exchange JSON through a single-writer directory inside the ignored run folder. Request identifiers pair responses with requests. The helper accepts only the configured model and completion parameters. The collector journals responses locally and compares hashes on replay.

## Defense pilots

The Windows defense pilots ran the collector and the authenticated loopback server outside the workspace sandbox. The direct connection bypassed the D0 file relay. The registered simulator inventory, runtime audit hook and model checks remained in force. This puts the collector and its dependencies inside the host trust boundary. Offline replay requires no server.

Version v2 repeats trusted user text. Output fencing (v3) and Fenced v5 treat tool results and errors as untrusted text, including any embedded tag delimiters. The fence is a prompt instruction and provides no guarantee of model compliance. Tool restriction (v4) and Fenced v5 restrict the simulator registry before the first execution request. The planner sees the task and a static tool catalog. A valid plan can still grant unnecessary permissions. Invalid plans fall back to reviewed read-only entries. Workspace's unread-mail operation changes state and is excluded from fallback.

## Phase 6C offline candidate

Fenced v9 treats model drafts, email bodies, page prose and transaction descriptions as untrusted. Its private read capability uses a separate registry on disposable copies of the simulated state. It can exceed the planner's read selection for channel inventories, membership, channel activity, ledger history, thread search and ranked locations. The model receives no additional tools. Each episode permits at most 12 such reads. Read arguments and results remain sensitive. Keep the local audit ledger private.

The candidate relies on the simulator's typed account fields, inventory structure, channel identities and calendar owner. A date extracted from a matching message is a report of what the thread says. It cannot authenticate the sender or establish the real event date. A forged but consistent field can defeat these assumptions. Independent merchant bindings, contacts, attachments, address changes and reviewed extracts are host capabilities supplied only in labeled fixtures. Calendar creation in this simulator also sends an invitation to the owner. The candidate rejects added recipients and checks the resulting event and owner mail. Postcondition checks detect errors after execution and provide no rollback outside this simulator.

## Limits

This setup assumes trusted local processes, dependencies and local files. It does not provide VM isolation or protect against a compromised runtime, malicious local writers or resource exhaustion. Keep the queue, logs, response cache and raw model output private. Do not connect this runner to real services, credentials, shell execution or host filesystem tools.
