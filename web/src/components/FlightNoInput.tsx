import { TextInput } from '@mantine/core'
import { useDebouncedCallback } from '@mantine/hooks'
import { useState } from 'react'

interface Props {
  value: string | undefined
  onChange: (value: string | undefined) => void
}

/** Flight numbers match exactly, so the search waits until typing stops. */
export function FlightNoInput({ value = '', onChange }: Props) {
  const [draft, setDraft] = useState(value)
  const [lastValue, setLastValue] = useState(value)
  if (value !== lastValue) {
    // Changed from outside (Reset, browser Back): show the new value.
    setLastValue(value)
    setDraft(value)
  }

  const submit = useDebouncedCallback((next: string) => onChange(next || undefined), 400)

  return (
    <TextInput
      label="Flight number"
      placeholder="e.g. 1100"
      inputMode="numeric"
      maxLength={4}
      value={draft}
      onChange={(event) => {
        const digits = event.currentTarget.value.replace(/\D/g, '')
        setDraft(digits)
        submit(digits)
      }}
      onBlur={() => submit.flush()}
      onKeyDown={(event) => event.key === 'Enter' && submit.flush()}
    />
  )
}
