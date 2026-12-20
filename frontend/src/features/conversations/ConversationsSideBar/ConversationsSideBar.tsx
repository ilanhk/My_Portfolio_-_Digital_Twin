import { useEffect } from 'react'
import { useDispatch, useSelector, useStore } from 'react-redux'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import type { AppDispatch, RootState } from '../../../app/store'
import { startNewChat } from '../../chat/state/chatSlice'
import { generateConversationTitle, loadConversations } from '../state/conversationsSlice'
import styles from './ConversationsSideBar.module.css'

export default function ConversationsSideBar() {
  const dispatch = useDispatch<AppDispatch>()
  const store = useStore<RootState>()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const selectedConversation = searchParams.get('conversation')
  const { items, status, error, hasMore, titleErrors, titleRequests } = useSelector(
    (state: RootState) => state.conversationsReducer,
  )

  useEffect(() => {
    void dispatch(loadConversations(0))
  }, [dispatch])

  function newChat() {
    dispatch(startNewChat())
    navigate('/#chat')
  }

  async function generateTitle(id: number) {
    const userId = store.getState().authReducer.user?.id
    const action = await dispatch(generateConversationTitle(id))
    const auth = store.getState().authReducer
    if (generateConversationTitle.fulfilled.match(action) && auth.isAuthenticated &&
        (userId === undefined || auth.user?.id === userId)) {
      void dispatch(loadConversations(0))
    }
  }

  return (
    <aside className={styles.sidebar} aria-label="Conversations">
      <button className={styles.newChat} type="button" onClick={newChat}>+ New chat</button>
      <h2 className={styles.heading}>Your chats</h2>
      <nav className={styles.list} aria-label="Conversation history">
        {items.map((conversation) => (
          <div key={conversation.id}>
            <Link
              to={`/?conversation=${conversation.id}#chat`}
              aria-current={selectedConversation === String(conversation.id) ? 'page' : undefined}
              className={selectedConversation === String(conversation.id) ? `${styles.link} ${styles.active}` : styles.link}
            >
              {conversation.title || 'Untitled conversation'}
            </Link>
            {titleRequests[conversation.id] && <small className={styles.hint}>Naming chat...</small>}
            {titleErrors[conversation.id] && (
              <div className={styles.hint} role="alert">
                <span>Could not generate title. </span>
                <button type="button" onClick={() => void generateTitle(conversation.id)}>Retry</button>
              </div>
            )}
            {!conversation.title_generated && !titleRequests[conversation.id] && !titleErrors[conversation.id] && (
              <button className={styles.hint} type="button" onClick={() => void generateTitle(conversation.id)}>Generate title</button>
            )}
          </div>
        ))}
      </nav>
      {status === 'loading' && <p className={styles.hint}>Loading chats...</p>}
      {status === 'succeeded' && items.length === 0 && <p className={styles.hint}>No chats yet.</p>}
      {error && <p className={styles.hint} role="alert">{error} <button type="button" onClick={() => void dispatch(loadConversations(0))}>Retry</button></p>}
      {hasMore && <button type="button" disabled={status === 'loading'} onClick={() => void dispatch(loadConversations(items.length))}>Load more</button>}
    </aside>
  )
}
