import { Group, Input, RangeSlider, Text } from '@mantine/core'
import { useState } from 'react'
import classes from './RangeFilter.module.css'

interface Props {
  label: string
  max: number
  step: number
  /** undefined = no limit on that side */
  low: number | undefined
  high: number | undefined
  format: (value: number) => string
  onChange: (low: number | undefined, high: number | undefined) => void
}

/** Two-handled slider from 0 to `max`. A handle at the end of the track means "no limit". */
export function RangeFilter({ label, max, step, low, high, format, onChange }: Props) {
  // While dragging only the slider moves. The search runs once, when the handle is released.
  const [dragged, setDragged] = useState<[number, number] | null>(null)
  const [from, to] = dragged ?? [Math.min(low ?? 0, max), Math.min(high ?? max, max)]

  const idle = from === 0 && to === max
  let text = `${format(from)} to ${format(to)}`
  if (idle) text = 'Any'
  else if (to === max) text = `${format(from)} or more`
  else if (from === 0) text = `Up to ${format(to)}`

  return (
    <div>
      <Group justify="space-between" mb={6}>
        <Input.Label labelElement="div">{label}</Input.Label>
        <Text size="sm" c="dimmed">
          {text}
        </Text>
      </Group>
      <RangeSlider
        mx={8}
        // The theme already sets classes for the thumb, so this one goes on the root.
        className={idle ? classes.idle : undefined}
        size="sm"
        max={max}
        step={step}
        minRange={0}
        label={null}
        thumbFromLabel={`${label}, minimum`}
        thumbToLabel={`${label}, maximum`}
        value={[from, to]}
        onChange={setDragged}
        onChangeEnd={([newFrom, newTo]) => {
          setDragged(null)
          onChange(newFrom === 0 ? undefined : newFrom, newTo === max ? undefined : newTo)
        }}
      />
    </div>
  )
}
