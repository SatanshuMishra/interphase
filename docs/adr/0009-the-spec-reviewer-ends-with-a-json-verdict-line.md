# The spec reviewer ends its reply with a JSON verdict line, read from its own transcript

Status: superseded by ADR-0012

The spec reviewer ends its reply with one line holding only a JSON object with the keys approved and issues, and the run summary reads that line from the last dispatched reviewer's own transcript; a missing or malformed line records both as unknown, never as approval. We chose this over the Status line the reviewer wrote first, which was matched as exact text and failed under harness prefixes and markdown, and over reading the reply from the tool's result, which a background dispatch returns before the reviewer has answered.
