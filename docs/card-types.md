# Card Types

**English** | [简体中文](card-types.zh-CN.md)

AnkiNote has five ways in, all on the **Generate** page: **Word**, **Phrase**,
**Sentence**, **From text**, and **Knowledge**. This page says what to type for each,
what the card holds, and how to use the less obvious ones.

Every way in works the same around the card:

- **One at a time**: type it and press Enter. Each becomes its own row in the
  queue; generating never blocks, so type the next while earlier rows finish.
  (For a whole word list, the CLI's `batch --file` takes one per line.)
- **Check before you save**: the preview shows the real card, front and back,
  in the theme Anki will use. **Edit fields** changes any field,
  **Regenerate** makes the card again, **Save to Anki** saves it.
- **Problems with what you typed are flagged, not hidden**: a misspelling, a
  line with several items, or text in the wrong language shows above the card
  with a one-click fix (**Use "…"**, **Split into 2 lines**, **Keep as is**).
- **Pictures and audio follow your models**: with an image or speech model set
  up in Settings → Models, every card that can use one gets it.

<a id="word"></a>

## Word

**Type** a word the way you met it. A regular form (*walked*,
*boxes*, *busier*) gets the card for its dictionary form; an irregular form
(*went*, *teeth*, *worse*) keeps a card of its own that says what it is a form
of and lists all the forms (*go – went – gone*). A clear misspelling is
corrected and flagged; when you meant the spelling as typed, pick
**Keep as is**.

**The card** gives the word's part of speech, level, pronunciation and audio,
then on the back: its one to three most common meanings in both languages, a
picture when the meaning can be drawn, its forms, examples with audio, common
collocations, confusions, and a memory hook. Confusions are written for your
native language: a false friend first when your language has one (for a
Japanese speaker, *claim* is not クレーム), then mix-ups speakers of your
language really make.

**Choose the senses** (web app): a word with more than one sense first shows
its senses by part of speech, the common ones already checked. Check the
ones you want to learn, then **Make the card**: the meanings, examples and
picture are about exactly those. **Change
senses** above a made card goes back to the list. A word picked from a
text skips this, since the sentence says which sense; the CLI makes the
card with the common senses.

Each part of speech you keep (*dream*, noun and verb) makes a note of its
own.

**Anki makes three cards from each note:**

| Card | Front | You answer with |
| --- | --- | --- |
| Recognition | the word | its meaning |
| Recall | the meaning | the word, said aloud |
| Spelling | the meaning and the audio | the word, typed |

Turn on sibling burying so one card doesn't give away another on the same day;
see [Anki Deck & FSRS Setup](anki-setup.md).

<a id="phrase"></a>

## Phrase

**Type** an idiom, a phrasal verb, or a fixed expression, in any form: *lost track of time* becomes the card for *lose track of*. Where an
object goes, the phrase says *someone* or *something* (*talk someone into
something*).

**The card** gives the meaning, the usage pattern, examples with audio, other
senses worth knowing, confusions, a memory hook, and related expressions. As
with a word, a phrase with more than one sense lets you choose them first
(up to three).

**Anki makes two cards from each note:** Recognition (the phrase, answer with
its meaning) and Recall (the meaning with a short hint, answer with the
phrase).

<a id="sentence"></a>

## Sentence

For sentences you want to be able to say yourself, not only understand: a line
from a show, something a native speaker said, a sentence you keep getting
wrong.

**Type** a sentence in the language you're learning. Keep it short: one
sentence, one card.

**Or take a photo** of the page you're reading: the camera icon beside
**Generate** opens the phone's camera, the picture icon takes a picture
already on it, such as a screenshot (on a computer, choose a picture or
paste a screenshot). The
main model reads the text, and its sentences take the place of the box: tick
the ones worth a card and generate. The photo stays in view, so you can check
what was read and tick more while its cards wait; once they're all saved it
goes, ready for the next page. A sentence with words it couldn't make out can't be ticked
(retake the photo to get it), and a photo without text in the language you're
learning is turned down with the reason. **Remove photo** goes back to typing.
It needs a main model that can read pictures.

**The card** is a production card. The front shows the sentence in your native
language; you say it in the language you're learning. The back shows the
sentence with audio, its key phrases, and notes on the grammar and word choice
a speaker of your language would get wrong.

The card keeps your sentence exactly as typed, because it's what you will
memorize. When it looks wrong, the problem is flagged (**Possible typo**, with
the corrected sentence one click away) and you decide. Several sentences on one
line can be split into one card each.

Sentence cards translate, so they need a card language other than the one
you're learning. With cards explained in the language itself (English for
English, beta), use word and phrase cards.

<a id="from-text"></a>

## From text

Pick words out of something you're reading instead of typing them.

1. Switch **Generate** to **From text**, paste a sentence or a paragraph, and
   select **Mark words**. Or take a photo of the page with the camera or
   picture icon beside it: the text read from it goes straight to step 2,
   with the photo kept beside it.
2. Tap the words and phrases you don't know. For a phrase, tapping all its
   words is surest; tapping one also works (*track* in *I lost track of time*
   finds *lose track of*). On a keyboard, ← → move and Space marks.
3. Select **Sort**. Your marks become a list in dictionary form, with a short
   gloss of the sense used in your text.
4. Go through the list: uncheck what you don't want, edit an item, switch it
   between word and phrase, or tick **Sentence card** for a sentence you want
   to say yourself.
5. Generate. Each card is made with its source sentence, so it covers the
   sense used there, not every sense of the word.

Words already made into cards are marked in the text, so you can come back to
the same text. From text works for English and Spanish so far.

<a id="stem"></a>

## Knowledge

For anything you want to remember that isn't a word or phrase to learn: a
concept to understand (*What is opportunity cost?*), a grammar point (*present
perfect vs past simple*), a formula, a method, or a problem you got wrong, on
any subject. A word or phrase of the language you're learning makes a better
word or phrase card (audio, examples); when you ask about one here on Auto, the row
offers to make that card instead. Answers to rules that change by year or
country (taxes, deadlines) are worth checking against the source.

**Type** a question or a topic (*What is a derivative?*), or **take a photo**
of a problem: the camera icon beside **Generate** opens the phone's camera,
the picture icon takes a screenshot (on a computer, choose a picture, or
paste or drop one). The photo goes with what you type, so the box can say
which part or what to explain (*only 3(b)*), or stay empty. A photo the model
can't use (unreadable, no question, or several questions without saying which)
is turned down with the reason; **Back to the photo** puts it and your text
back in the box to say which question or retake it. It needs a main
model that can read pictures. One card per request. The card is written in the language you ask
in; its tags are always English.

**Pick a type**, or leave it on **Auto** to let the model choose:

| Type | Front | Back |
| --- | --- | --- |
| Concept | one recall question | a short answer, then the intuition and the usual misreading |
| Formula | asks for a named law or relationship | the formula, what it means, each symbol, when it holds, and where it comes from |
| Problem | the problem, as given | the answer, the steps, and how you could have come up with the method |

A diagram is drawn only when it
helps (the triangle for Pythagoras, not for algebra), and only with an image
model set up. **Thinking depth** trades time and cost for care; Auto is
medium.

**Before saving:**

- **Edit fields** changes any field; write math between `\( \)` in a sentence
  or `\[ \]` on its own line.
- When a formula doesn't render, **Fix with AI** repairs only those formulas.
- **Rewrite with AI** replaces the whole card from what you ask for
  (*simpler*, *add an example*, *the formula is wrong*) and can change its
  type, Procedure included; **Undo** brings the old card back.

**Ask a follow-up**: after saving a Problem card, type something like *How
would I come up with this myself?* and select **Rewrite**. **Save again** keeps
both cards: the solution and the one on finding the method.
