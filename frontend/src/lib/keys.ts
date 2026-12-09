/**
 * The Enter that confirms an input method's candidate (Chinese, Japanese,
 * Korean) belongs to the input method, not to the page. Safari reports it
 * with `isComposing` false, but keyCode 229.
 */
export function composing(event: KeyboardEvent): boolean {
  return event.isComposing || event.keyCode === 229;
}
