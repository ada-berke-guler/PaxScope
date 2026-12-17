import { Anchor } from '@mantine/core'
import { focusResults, RESULTS_ID } from '../utils/results'
import classes from './SkipLink.module.css'

/** The filters are many tab stops. This jumps over them. */
export function SkipLink() {
  return (
    <Anchor
      href={`#${RESULTS_ID}`}
      className={classes.link}
      onClick={(event) => {
        // The URL holds the search, so it should not get a #results.
        event.preventDefault()
        focusResults()
      }}
    >
      Skip to results
    </Anchor>
  )
}
