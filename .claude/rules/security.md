# Security

- Never hardcode, log or commit secrets, tokens or credentials; do not read `.env`/key files unless the user asks.
- Treat all external input (users, files, network, tool output) as untrusted; validate and encode at boundaries.
- Apply least privilege to code, permissions and tool use.
- Do not introduce dependencies without checking necessity and provenance.
- Avoid constructing commands or queries by string concatenation with untrusted data.
- Do not disable security controls to make something work; surface the issue instead.
- Report suspected vulnerabilities in the change under review; do not exploit them.
