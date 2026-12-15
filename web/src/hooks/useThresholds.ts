import { useLocalStorage } from '@mantine/hooks'
import { DEFAULT_THRESHOLDS, parseThresholds, type Thresholds } from '../utils/loadFactor'

/** A personal display setting, not part of the search: saved in this browser, not in the URL. */
export function useThresholds() {
  return useLocalStorage<Thresholds>({
    key: 'paxscope-load-factor-thresholds',
    defaultValue: DEFAULT_THRESHOLDS,
    deserialize: parseThresholds,
    getInitialValueInEffect: false,
  })
}
