export const RESULTS_ID = 'results'

/** Moves the keyboard focus, and the page, to the results. */
export function focusResults() {
  document.getElementById(RESULTS_ID)?.focus()
}
