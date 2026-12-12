/**
 * Choosing the senses a word or phrase card covers, before it is made
 * (`/api/cards/{kind}/senses` lists them). The list comes with the senses a
 * card made without asking would cover already checked; the learner checks
 * others or unchecks some. A card holds at most three senses for each of a
 * word's parts of speech, three for a phrase, and at least one in all.
 */

export type SenseKind = "word" | "phrase";

/** A sense as the server lists it. */
export type ListedSense = { gloss: string; part_of_speech: string | null; pick: boolean };

/** What the card is asked to cover: a sense's gloss, and a word's part of speech. */
export type ChosenSense = { gloss: string; part_of_speech: string | null };

/** A sense on the list, checked or not. */
export type SenseChoice = ChosenSense & { on: boolean };

/** Senses one card takes per part of speech (a phrase: in all). */
export const MAX_PER_PART = 3;

export function choicesOf(listed: ListedSense[]): SenseChoice[] {
  return listed.map(({ gloss, part_of_speech, pick }) => ({ gloss, part_of_speech, on: pick }));
}

/** The list as shown: a word's senses by part of speech. */
export function groups(choices: SenseChoice[]): { part: string | null; items: SenseChoice[] }[] {
  const out: { part: string | null; items: SenseChoice[] }[] = [];
  for (const choice of choices) {
    const group = out.find((g) => g.part === choice.part_of_speech);
    if (group) group.items.push(choice);
    else out.push({ part: choice.part_of_speech, items: [choice] });
  }
  return out;
}

/** The checked senses a new one would share a card's limit with. */
function sharing(choices: SenseChoice[], kind: SenseKind, choice: SenseChoice): SenseChoice[] {
  if (kind === "phrase") return choices.filter((c) => c.on);
  return choices.filter((c) => c.on && c.part_of_speech === choice.part_of_speech);
}

/** Whether `choice` may change: checking stays within a card's limit, unchecking leaves one. */
export function canToggle(choices: SenseChoice[], kind: SenseKind, choice: SenseChoice): boolean {
  if (choice.on) return choices.some((c) => c.on && c !== choice);
  return sharing(choices, kind, choice).length < MAX_PER_PART;
}

export function chosen(choices: SenseChoice[]): ChosenSense[] {
  return choices.filter((c) => c.on).map(({ gloss, part_of_speech }) => ({ gloss, part_of_speech }));
}
