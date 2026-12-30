import { useEffect, useRef, useState } from 'react'
import type { SubmitEvent } from 'react'
import { useDispatch, useSelector, useStore } from 'react-redux'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import IconButton from '@mui/material/IconButton'
import SendIcon from '@mui/icons-material/Send'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import type { AppDispatch, RootState } from '../../../app/store'
import { generateConversationTitle, loadConversations } from '../../conversations/state/conversationsSlice'
import { loadConversationMessages, sendMessage as sendMessageAction } from '../state/chatSlice'
import {
  useSelectChatMessages,
  useSelectChatStatus,
  useSelectChatError,
  useSendMessage,
} from '../state/chatHooks'
import styles from './ChatScreen.module.css'

const SUGGESTED_PROMPTS = [
  "Summarize Ilan's experience in 30 seconds",
  'What did you ship at Cibus?',
  'How does this digital twin work?',
  'Are you open to full-stack or backend roles?',
]

export default function ChatScreen({ historyEnabled = false }: { historyEnabled?: boolean }) {
  const [text, setText] = useState('')
  const messagesRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)
  const messages = useSelectChatMessages()
  const status = useSelectChatStatus()
  const error = useSelectChatError()
  const sendMessage = useSendMessage()
  const dispatch = useDispatch<AppDispatch>()
  const store = useStore<RootState>()
  const historyLoaded = useSelector((state: RootState) => state.chatReducer.historyLoaded)
  const conversationId = useSelector((state: RootState) => state.chatReducer.conversationId)
  const navigate = useNavigate()
  const location = useLocation()
  const locationKey = useRef(location.key)
  const mounted = useRef(false)

  useEffect(() => {
    locationKey.current = location.key
  }, [location.key])

  useEffect(() => {
    mounted.current = true
    return () => { mounted.current = false }
  }, [])

  useEffect(() => {
    const container = messagesRef.current
    if (container) container.scrollTop = container.scrollHeight
  }, [messages, status])

  async function sendChatMessage(raw: string) {
    const message = raw.trim()
    if (!message || status === 'loading' || !historyLoaded) return

    const keyAtSubmit = location.key
    const userAtSubmit = store.getState().authReducer.user?.id
    const signedIn = store.getState().authReducer.isAuthenticated
    const pending = sendMessage({ message })
    setText('')
    const action = await pending
    if (!signedIn) return
    const auth = store.getState().authReducer
    if (!auth.isAuthenticated || (userAtSubmit !== undefined && auth.user?.id !== userAtSubmit)) return
    if (!sendMessageAction.fulfilled.match(action)) {
      void dispatch(loadConversations(0))
      return
    }

    if (historyEnabled && action.payload.is_new && mounted.current &&
        locationKey.current === keyAtSubmit &&
        store.getState().chatReducer.conversationId === action.payload.conversation_id) {
      navigate(`/?conversation=${action.payload.conversation_id}#chat`, { replace: true })
    }

    if (action.payload.is_new) {
      void dispatch(loadConversations(0))
      const titleAction = await dispatch(generateConversationTitle(action.payload.conversation_id))
      const finalAuth = store.getState().authReducer
      if (generateConversationTitle.fulfilled.match(titleAction) && finalAuth.isAuthenticated &&
          (userAtSubmit === undefined || finalAuth.user?.id === userAtSubmit)) {
        void dispatch(loadConversations(0))
      }
    } else {
      void dispatch(loadConversations(0))
    }
  }

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    await sendChatMessage(text)
  }

  const showSuggestions =
    messages.length === 0 && historyLoaded && status !== 'loading' && status !== 'loadingHistory'

  return (
    <section id="chat" className={styles.chat}>
      <h2 className={styles.chat_title}>Chat with my digital twin</h2>
      <p>
        You are chatting with AI. Messages are stored and sent to OpenAI.
        Avoid sharing sensitive information. <Link to="/privacy">Privacy and deletion requests</Link>.
      </p>
      {conversationId !== null && (
        <p>Conversation reference: {conversationId}. Keep it for deletion requests; it does not verify identity.</p>
      )}

      <div ref={messagesRef} className={styles.messages} aria-live="polite">
        {showSuggestions && (
          <div className={styles.suggestions}>
            <p className={styles.suggestionsLabel}>Try a question</p>
            <div className={styles.suggestionList}>
              {SUGGESTED_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  className={styles.suggestion}
                  onClick={() => void sendChatMessage(prompt)}
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        )}
        {messages.map((message, index) => (
          <div
            key={index}
            className={`${styles.bubble} ${
              message.role === 'user' ? styles.user : styles.assistant
            }`}
          >
            <strong>{message.role === 'user' ? 'You' : 'Assistant'}:</strong>
            <div className={styles.messageContent}>
              {message.role === 'assistant' ? (
                <ReactMarkdown
                  remarkPlugins={[remarkGfm]}
                  skipHtml
                  components={{
                    a: ({ node: _node, ...props }) => (
                      <a {...props} target="_blank" rel="noopener noreferrer" />
                    ),
                  }}
                >
                  {message.content}
                </ReactMarkdown>
              ) : (
                <p>{message.content}</p>
              )}
            </div>
            {message.replyFailed && (
              <div className={styles.replyFailed}>
                <small>No reply received. The message may have been received; check before resending.</small>
                <button
                  type="button"
                  className={styles.retry}
                  disabled={!!text.trim() || status === 'loading' || !historyLoaded}
                  onClick={() => {
                    setText(message.content)
                    inputRef.current?.focus()
                  }}
                >
                  Edit and retry
                </button>
                {!!text.trim() && <small>Clear the draft to retry this message.</small>}
              </div>
            )}
          </div>
        ))}
        {status === 'loadingHistory' && <p>Loading conversation...</p>}
        {status === 'loading' && (
          <div className={`${styles.bubble} ${styles.assistant}`}>
            <strong>Assistant:</strong>
            <div className={styles.messageContent}>Thinking…</div>
          </div>
        )}
      </div>

      {error && <p role="alert">{error}</p>}
      {!historyLoaded && status === 'failed' && conversationId !== null && (
        <button type="button" onClick={() => void dispatch(loadConversationMessages(conversationId))}>
          Retry loading conversation
        </button>
      )}

      <form className={styles.form} onSubmit={handleSubmit}>
        <textarea
          ref={inputRef}
          aria-label="Your message"
          placeholder="Type a message (Shift+Enter for a new line)"
          rows={2}
          value={text}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'Enter' && !event.shiftKey && !event.ctrlKey &&
                !event.altKey && !event.metaKey && !event.nativeEvent.isComposing &&
                event.nativeEvent.keyCode !== 229) {
              event.preventDefault()
              event.currentTarget.form?.requestSubmit()
            }
          }}
          disabled={status === 'loading' || !historyLoaded}
        />
        <IconButton
          type="submit"
          aria-label="Send message"
          color="primary"
          className={styles.sendButton}
          disabled={!text.trim() || status === 'loading' || !historyLoaded}
        >
          <SendIcon />
        </IconButton>
      </form>
    </section>
  )
}