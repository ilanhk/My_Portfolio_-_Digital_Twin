import ChatScreen from '../../features/chat/ChatScreen/ChatScreen'
import ProjectsScreen from '../../features/projects/ProjectScreen/ProjectScreen'
import styles from './HomeScreen.module.css'

const HomeScreen = () => {
  return (
    <div>
      <ChatScreen />
      <hr className={styles.divider} />
      <ProjectsScreen />
    </div>
  )
}

export default HomeScreen