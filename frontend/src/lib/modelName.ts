/**
 * A model id as people read it: without LiteLLM's provider prefix
 * ("gemini/", "fal_ai/"). The provider is named next to it anyway.
 */
export function displayModel(model: string): string {
  return model.replace(/^[a-z_]+\//, "");
}
