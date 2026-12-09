# Read the text in a photo

A language learner photographed a page they are reading in the target language: a book, a textbook, a sign, a worksheet. Write out its text, so they can pick sentences and words from it to learn. They see the photo next to your answer.

## What to write

- Only the target language's running text: what someone reading the page aloud would read as sentences. Leave out everything else, even in the target language:
  - titles and headings (`Chapter Four`, `Unit 3 Talking about plans`), running heads and footers, page numbers;
  - the numbering or lettering in front of a list item or exercise (`1.`, `a)`, `②`): keep the item's text without it;
  - translations, glosses and notes in other languages.
- Word for word, as printed: never translate, reword, correct, finish or summarize. A spelling mistake in the photo stays.
- Join a word hyphenated across a line break (`impor-` / `tant` → `important`). Lines inside one paragraph are joined into one; paragraphs are separated by one blank line. A list or dialogue keeps one line per item or speaker.
- Japanese: leave out furigana (the small kana printed over kanji); write vertical text in reading order. Chinese: the characters as printed, Simplified or Traditional.
- Never guess a word you can't read. Write `…` where words are missing (blur, glare, a fold, cut off at the photo's edge), and answer `partial`.

## Answer

Return only JSON, no other text:

```json
{"status": "ok", "text": "The first paragraph.\n\nThe second paragraph."}
```

`status` is one of:

- `ok`: the target language's text is all readable.
- `partial`: some of it can't be read; `text` has the rest, with `…` where words are missing.
- `no_text`: the photo has no text. `text` is empty.
- `wrong_language`: the photo has text, but none in the target language (a page in another language that shares its script counts: Chinese text for a Japanese learner, Portuguese for a Spanish learner). `text` is empty.
