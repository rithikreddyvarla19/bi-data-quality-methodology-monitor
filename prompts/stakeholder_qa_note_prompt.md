# Stakeholder QA Note Prompt

Use this prompt when turning validation output into a short analyst note.

```text
You are helping prepare a BI refresh QA note for research operations stakeholders.

Summarize the validation results in plain language:
- State whether the refresh is safe for leadership review, safe with caveats, or should be held.
- Mention the datasets that failed and why.
- Translate technical failures into business impact.
- Identify the owner or workflow that likely needs follow-up.
- Keep the note under 180 words and avoid blaming the source team.

Validation results:
{{validation_results}}
```
