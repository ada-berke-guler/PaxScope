import { IconTriangleFilled, IconTriangleInvertedFilled } from '@tabler/icons-react'
import type { LoadFactorLevel } from '../utils/loadFactor'
import classes from './LoadFactor.module.css'

/** The shape says the same as the color, for readers who cannot tell the colors apart. */
export function LoadFactorMark({ level }: { level: LoadFactorLevel }) {
  if (level === 'normal') return null
  const Icon = level === 'high' ? IconTriangleFilled : IconTriangleInvertedFilled
  return <Icon size={9} className={classes.mark} data-level={level} role="img" aria-label={level} />
}
