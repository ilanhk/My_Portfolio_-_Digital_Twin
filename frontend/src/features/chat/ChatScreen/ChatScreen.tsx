import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import IconButton from '@mui/material/IconButton'
import SendIcon from '@mui/icons-material/Send'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import {
  useSelectChatMessages,
  useSelectChatStatus,
  useSelectChatError,
  useSendMessage,
} from '../state/chatHooks'
import styles from './ChatScreen.module.css'

export default function ChatScreen() {
  const [text, setText] = useState('')
  const messagesRef = useRef<HTMLDivElement>(null)
  const messages = useSelectChatMessages()
  const status = useSelectChatStatus()
  const error = useSelectChatError()
  const sendMessage = useSendMessage()

  useEffect(() => {
    const container = messagesRef.current
    if (container) container.scrollTop = container.scrollHeight
  }, [messages, status])

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!text.trim() || status === 'loading') return

    void sendMessage({ message: text.trim() })
    setText('')
  }

  return (
    <section id="chat" className={styles.chat}>
      <h2>Chat with my digital twin</h2>

      <div ref={messagesRef} className={styles.messages} aria-live="polite">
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
            {message.replyFailed && <small className={styles.replyFailed}>No reply received</small>}
          </div>
        ))}
        {status === 'loading' && (
          <div className={`${styles.bubble} ${styles.assistant}`}>
            <strong>Assistant:</strong>
            <div className={styles.messageContent}>Thinking…</div>
          </div>
        )}
      </div>

      {error && <p role="alert">{error}</p>}

      <form className={styles.form} onSubmit={handleSubmit}>
        <input
          aria-label="Your message"
          value={text}
          onChange={(event) => setText(event.target.value)}
          disabled={status === 'loading'}
        />
        <IconButton
          type="submit"
          aria-label="Send message"
          color="primary"
          className={styles.sendButton}
          disabled={!text.trim() || status === 'loading'}
        >
          <SendIcon />
        </IconButton>
      </form>
    </section>
  )
}