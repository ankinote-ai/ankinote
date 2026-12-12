# Anki Deck & FSRS Setup

AnkiNote files cards under one top-level deck, `AnkiNote` by default (older installs keep `AINote`; you can rename it in **Settings → Anki**):

```text
AnkiNote
├── AnkiNote::Words
├── AnkiNote::Phrases
├── AnkiNote::Sentences
└── AnkiNote::Knowledge
```

Installs from before knowledge cards had that name keep their `STEM` subdeck
with Anki Desktop until you rename it to `Knowledge` there; Built-in Anki
renames it for you.

Subdecks do not inherit their parent's preset in Anki, so configure a shared preset once:

1. Open **Options** on the top-level `AnkiNote` deck, create a preset, and turn on **FSRS**.
2. Turn on **Bury new siblings** and **Bury review siblings**. Each word generates three cards (recognition, recall, spelling); burying keeps one card from giving away another on the same day.
3. Set **New card gather order** to **Ascending position** so new cards appear in the order you created them. Anki's default (**Deck**) pulls one subdeck at a time, which puts `Words` last.
4. Choose **Save to All Subdecks** from the dropdown next to **Save**.

## Recommended Defaults

Keep the remaining defaults:

- **Desired retention:** `0.90`
- **Learning steps:** under a day
- **New cards/day:** `20` (since a word creates three cards, 20 new cards is about seven new words)

Study from the top-level `AnkiNote` deck: its daily limits cap all four subdecks together.
