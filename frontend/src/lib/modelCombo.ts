/** The models a typed id narrows the list to: all while nothing is typed, else those containing it (any case). */
export function filterModels(options: string[], typed: string): string[] {
  const query = typed.trim().toLowerCase();
  if (!query) return options;
  return options.filter((option) => option.toLowerCase().includes(query));
}
