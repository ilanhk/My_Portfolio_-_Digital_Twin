import { useEffect, useState } from 'react'
import TimeSeriesBarChart, { type Range } from '../../../components/TimeSeriesBarChart/TimeSeriesBarChart'
import {
  useLoadUserStats,
  useSelectUserStats,
  useSelectUserStatsStatus,
} from '../state/usersHooks'
import styles from './UsersCreatedChart.module.css'

export function UsersCreatedChart() {
  const [range, setRange] = useState<Range>('day')
  const stats = useSelectUserStats()
  const status = useSelectUserStatsStatus()
  const loadStats = useLoadUserStats()

  useEffect(() => {
    loadStats(range)
  }, [loadStats, range])

  return (
    <div className={styles.card}>
      <TimeSeriesBarChart
        title="Users created"
        color="#6b4fa0"
        height={150}
        data={stats}
        range={range}
        onRangeChange={setRange}
        loading={status === 'idle' || status === 'loading'}
        error={status === 'failed'}
        onRetry={() => { void loadStats(range) }}
      />
    </div>
  )
}