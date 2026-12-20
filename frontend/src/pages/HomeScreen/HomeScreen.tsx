import ChatScreen from '../../features/chat/ChatScreen/ChatScreen'
import ChatPage from '../../features/chat/ChatPage/ChatPage'
import { useSelectIsAuthenticated } from '../../features/auth/state/authHooks'
import ProjectsScreen from '../../features/projects/ProjectScreen/ProjectScreen'
import styles from './HomeScreen.module.css'

const HomeScreen = () => {
  const isAuthenticated = useSelectIsAuthenticated()

  return (
    <div>
      {isAuthenticated ? <ChatPage /> : <ChatScreen />}
      <hr className={styles.divider} />
      <ProjectsScreen />
    </div>
  )
}

export default HomeScreen