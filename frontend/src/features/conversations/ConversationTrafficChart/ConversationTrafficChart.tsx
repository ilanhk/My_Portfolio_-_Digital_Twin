import { useEffect, useState } from 'react'
import TimeSeriesBarChart, { type Range } from '../../../components/TimeSeriesBarChart/TimeSeriesBarChart'
import {
  useLoadConversationStats,
  useSelectConversationStats,
  useSelectConversationStatsStatus,
} from '../state/conversationsHooks'
import styles from './ConversationTrafficChart.module.css'

export function ConversationTrafficChart() {
  const [range, setRange] = useState<Range>('day')
  const stats = useSelectConversationStats()
  const statsStatus = useSelectConversationStatsStatus()
  const loadStats = useLoadConversationStats()

  useEffect(() => {
    loadStats(range)
  }, [loadStats, range])

  return (
    <div className={styles.card}>
        <TimeSeriesBarChart
          height={150}
          title="Conversations Created: "
          color="#6b4fa0"
          data={stats}
          range={range}
          onRangeChange={setRange}
          loading={statsStatus === 'idle' || statsStatus === 'loading'}
          error={statsStatus === 'failed'}
          onRetry={() => { void loadStats(range) }}
        />
    </div>
  )
}