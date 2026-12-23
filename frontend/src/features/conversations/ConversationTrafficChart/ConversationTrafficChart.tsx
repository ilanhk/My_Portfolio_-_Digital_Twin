import { useEffect, useState } from 'react'
import TimeSeriesBarChart, { type Range } from '../../../components/TimeSeriesBarChart/TimeSeriesBarChart'
import {
  useLoadConversationStats,
  useSelectConversationStats,
  useSelectConversationStatsStatus,
} from '../state/conversationsHooks'

export function ConversationTrafficChart() {
  const [range, setRange] = useState<Range>('day')
  const stats = useSelectConversationStats()
  const statsStatus = useSelectConversationStatsStatus()
  const loadStats = useLoadConversationStats()

  useEffect(() => {
    loadStats(range)
  }, [loadStats, range])

  return (
    <TimeSeriesBarChart
      title="New conversations"
      color="#6b4fa0"
      data={stats}
      range={range}
      onRangeChange={setRange}
      loading={statsStatus === 'idle' || statsStatus === 'loading'}
      error={statsStatus === 'failed'}
    />
  )
}