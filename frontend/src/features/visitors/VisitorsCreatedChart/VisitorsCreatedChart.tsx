import { useEffect, useState } from 'react'
import TimeSeriesBarChart, { type Range } from '../../../components/TimeSeriesBarChart/TimeSeriesBarChart'
import {
  useLoadVisitorStats,
  useSelectVisitorStats,
  useSelectVisitorStatsStatus,
} from '../state/visitorsHooks'
import styles from './VisitorsCreatedChart.module.css'

export function VisitorsCreatedChart() {
  const [range, setRange] = useState<Range>('day')
  const stats = useSelectVisitorStats()
  const status = useSelectVisitorStatsStatus()
  const loadStats = useLoadVisitorStats()

  useEffect(() => {
    loadStats(range)
  }, [loadStats, range])

  return (
    <div className={styles.card}>
      <TimeSeriesBarChart
        title="Visitors created"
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