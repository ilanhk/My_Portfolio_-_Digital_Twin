import { ConversationTrafficChart } from '../../features/conversations/ConversationTrafficChart/ConversationTrafficChart'
import styles from './AdminScreen.module.css'

export default function AdminScreen() {
  return (
    <div className={styles.container}>
      <h2>Admin Screen</h2>
      <ConversationTrafficChart />
      token usage graph
      token left bar
    </div>
  )
}