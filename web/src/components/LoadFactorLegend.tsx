import { Button, Group, Popover, RangeSlider, Text } from '@mantine/core'
import { IconAdjustmentsHorizontal } from '@tabler/icons-react'
import { DEFAULT_THRESHOLDS, type LoadFactorLevel, type Thresholds } from '../utils/loadFactor'
import classes from './LoadFactor.module.css'
import { LoadFactorMark } from './LoadFactorMark'

interface Props {
  thresholds: Thresholds
  onChange: (thresholds: Thresholds) => void
}

export function LoadFactorLegend({ thresholds, onChange }: Props) {
  const { low, high } = thresholds
  const levels: [LoadFactorLevel, string][] = [
    ['low', `below ${low}%`],
    ['normal', `${low}% to ${high}%`],
    ['high', `${high}% and above`],
  ]

  return (
    <Group gap="xs">
      <Text size="sm" c="dimmed">
        Load factor
      </Text>
      {levels.map(([level, text]) => (
        <span key={level} className={classes.swatch} data-level={level}>
          <LoadFactorMark level={level} />
          {text}
        </span>
      ))}
      <Popover width={280} withArrow shadow="md" trapFocus>
        <Popover.Target>
          <Button
            variant="subtle"
            size="compact-sm"
            leftSection={<IconAdjustmentsHorizontal size={14} />}
          >
            Adjust
          </Button>
        </Popover.Target>
        <Popover.Dropdown>
          <Text size="sm" mb="xs">
            Color load factors below {low}% and from {high}%
          </Text>
          <RangeSlider
            mx={8}
            size="sm"
            max={100}
            minRange={5}
            label={null}
            thumbFromLabel="Low load factor limit"
            thumbToLabel="High load factor limit"
            value={[low, high]}
            onChange={([newLow, newHigh]) => onChange({ low: newLow, high: newHigh })}
          />
          <Button
            mt="md"
            size="compact-xs"
            variant="default"
            onClick={() => onChange(DEFAULT_THRESHOLDS)}
          >
            Back to {DEFAULT_THRESHOLDS.low}% and {DEFAULT_THRESHOLDS.high}%
          </Button>
        </Popover.Dropdown>
      </Popover>
    </Group>
  )
}
