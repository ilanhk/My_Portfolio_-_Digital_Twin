import { useEffect } from 'react'
import { useDispatch, useSelector, useStore } from 'react-redux'
import { useSearchParams } from 'react-router-dom'
import type { AppDispatch, RootState } from '../../../app/store'
import ConversationsSideBar from '../../conversations/ConversationsSideBar/ConversationsSideBar'
import ChatScreen from '../ChatScreen/ChatScreen'
import { loadConversationMessages, startNewChat } from '../state/chatSlice'
import styles from './ChatPage.module.css'

export default function ChatPage() {
  const [searchParams] = useSearchParams()
  const conversationId = searchParams.get('conversation')
  const dispatch = useDispatch<AppDispatch>()
  const store = useStore<RootState>()
  const selectedId = useSelector((state: RootState) => state.chatReducer.conversationId)
  const id = conversationId === null ? null : Number(conversationId)
  const invalid = id !== null && (!Number.isSafeInteger(id) || id < 1 || !/^[1-9]\d*$/.test(conversationId ?? ''))

  useEffect(() => {
    if (invalid || id === null) {
      dispatch(startNewChat())
    } else if (store.getState().chatReducer.conversationId !== id) {
      void dispatch(loadConversationMessages(id))
    }
  }, [dispatch, id, invalid, store])

  return (
    <div className={styles.layout}>
      <ConversationsSideBar />
      <main className={styles.content}>
        {invalid ? <p role="alert">Invalid conversation address.</p>
          : id !== null && selectedId !== id ? <p>Loading conversation...</p>
            : <ChatScreen historyEnabled />}
      </main>
    </div>
  )
}
