# Architecture and data flow

1. The browser authenticates with the FastAPI service and stores a short-lived JWT locally.
2. Imported messages are stored in PostgreSQL under a user-owned conversation.
3. AI routes load only conversations owned by the authenticated user.
4. Memory extraction writes structured memory rows to PostgreSQL, then embeds the same memory in Chroma.
5. Reply generation retrieves memories filtered by user ID and combines them with recent messages and the user's style profile.
6. Structured model outputs are validated with Pydantic before they reach storage or the UI.

The AI service has a deliberately narrow boundary. Missing credentials or transient provider failures produce conservative local fallbacks rather than blocking access to the user's data.

## Privacy and safety

- The application contains no messaging provider integration and no send endpoint.
- Sensitive traits are excluded from style analysis; it analyzes only observable writing form.
- Sentiment is conversational context, not a diagnosis or a claim about another person's internal state.
- Memory extraction is instructed to retain explicit, durable facts and avoid speculative inference.
- Users can delete memory records; production deployments should add account export and full erasure workflows.

