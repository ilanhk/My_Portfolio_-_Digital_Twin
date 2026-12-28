import { ConversationTrafficChart } from '../../features/conversations/ConversationTrafficChart/ConversationTrafficChart'
import { MessagesPerConversationsChart } from '../../features/conversations/MessagesPerConversationsChart/MessagesPerConversationsChart'
import { UsersCreatedChart } from '../../features/users/UsersCreatedChart/UsersCreatedChart'
import { VisitorsCreatedChart } from '../../features/visitors/VisitorsCreatedChart/VisitorsCreatedChart'
import styles from './AdminScreen.module.css'

export default function AdminScreen() {
  return (
    <div className={styles.container}>
      <h2>Admin Screen</h2>
      <div className={styles.chartsContainer}>
        <UsersCreatedChart />
        <VisitorsCreatedChart />
        <ConversationTrafficChart />
        <MessagesPerConversationsChart />
      </div>
    </div>
  )
}