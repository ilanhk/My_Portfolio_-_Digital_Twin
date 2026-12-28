import { useEffect } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import ChartDataTable from '../../../components/ChartDataTable/ChartDataTable'
import {
  useLoadMessagesPerConversation,
  useSelectMessagesPerConversation,
  useSelectMessagesPerConversationError,
  useSelectMessagesPerConversationStatus,
} from '../state/conversationsHooks'
import styles from './MessagesPerConversationsChart.module.css'

export function MessagesPerConversationsChart() {
  const data = useSelectMessagesPerConversation()
  const status = useSelectMessagesPerConversationStatus()
  const error = useSelectMessagesPerConversationError()
  const loadMessages = useLoadMessagesPerConversation()

  useEffect(() => {
    loadMessages()
  }, [loadMessages])

  return (
    <section className={styles.card}>
      <h2>Messages per conversation</h2>
      <p className={styles.description}>Last 20 conversations</p>
      {(status === 'idle' || status === 'loading') && <p role="status">Loading...</p>}
      {status === 'failed' && <div><p role="alert">Couldn’t load messages per conversation: {error}</p><button className={styles.retry} type="button" onClick={() => { void loadMessages() }}>Retry</button></div>}
      {status === 'succeeded' && data.length === 0 && <p>No data yet.</p>}
      {status === 'succeeded' && data.length > 0 && (
        <>
          <ResponsiveContainer width="100%" height={150}>
            <BarChart data={data}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="conversation_id" type="category" />
              <YAxis allowDecimals={false} width={36} />
              <Tooltip />
              <Bar dataKey="count" name="Messages" fill="#6b4fa0" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
          <ChartDataTable label="Messages per conversation" firstColumn="Conversation ID" rows={data.map((item) => ({ label: item.conversation_id, count: item.count }))} />
        </>
      )}
    </section>
  )
}