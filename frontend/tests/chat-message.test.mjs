import assert from 'node:assert/strict'
import { test } from 'node:test'
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { Provider } from 'react-redux'
import { configureStore } from '@reduxjs/toolkit'
import { createServer } from 'vite'
import { MemoryRouter } from 'react-router-dom'

test('assistant messages render formatted, safe links while user messages remain text', async () => {
  const server = await createServer({ server: { middlewareMode: true, ws: false }, appType: 'custom' })
  try {
    const { default: ChatScreen } = await server.ssrLoadModule('/src/features/chat/ChatScreen/ChatScreen.tsx')
    const store = configureStore({
      reducer: {
        chatReducer: () => ({
          messages: [
            { role: 'assistant', content: 'Contact:\n- Email: person@example.invalid\n- Website: https://example.invalid\n\n**Available:** Yes\n\n<script>alert(1)</script>' },
            { role: 'user', content: '**plain text**' },
          ],
          status: 'idle',
          error: null,
          historyLoaded: true,
          conversationId: null,
        }),
        authReducer: () => ({ isAuthenticated: false, user: null }),
      },
    })

    const html = renderToStaticMarkup(
      React.createElement(Provider, { store },
        React.createElement(MemoryRouter, null, React.createElement(ChatScreen))),
    )

    assert.match(html, /<ul>/)
    assert.match(html, /href="mailto:person@example\.invalid"/)
    assert.match(html, /href="https:\/\/example\.invalid"/)
    assert.match(html, /rel="noopener noreferrer"/)
    assert.match(html, /<strong>Available:<\/strong>/)
    assert.doesNotMatch(html, /<script/)
    assert.match(html, /\*\*plain text\*\*/)
    assert.match(html, /<textarea[^>]*aria-label="Your message"/)
    assert.match(html, /Shift\+Enter for a new line/)
  } finally {
    await server.close()
  }
})

test('failed chat messages offer a safe way to edit and retry', async () => {
  const server = await createServer({ server: { middlewareMode: true, ws: false }, appType: 'custom' })
  try {
    const { default: ChatScreen } = await server.ssrLoadModule('/src/features/chat/ChatScreen/ChatScreen.tsx')
    const store = configureStore({
      reducer: {
        chatReducer: () => ({
          messages: [{ role: 'user', content: 'Please retry', replyFailed: true }],
          status: 'failed',
          error: 'Unable to connect.',
          historyLoaded: true,
          conversationId: null,
        }),
        authReducer: () => ({ isAuthenticated: false, user: null }),
      },
    })
    const html = renderToStaticMarkup(
      React.createElement(Provider, { store },
        React.createElement(MemoryRouter, null, React.createElement(ChatScreen))),
    )
    assert.match(html, /Edit and retry/)
    assert.match(html, /may have been received/)
    assert.match(html, /role="alert"/)
  } finally {
    await server.close()
  }
})
