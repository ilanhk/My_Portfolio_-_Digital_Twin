import assert from 'node:assert/strict'
import { test } from 'node:test'
import React from 'react'
import { renderToString } from 'react-dom/server'
import { Provider } from 'react-redux'
import { configureStore } from '@reduxjs/toolkit'
import { MemoryRouter } from 'react-router-dom'
import { createServer } from 'vite'

test('header shows login or user initials based on authentication', async () => {
  const server = await createServer({ server: { middlewareMode: true, ws: false }, appType: 'custom' })
  try {
    const { default: Header } = await server.ssrLoadModule('/src/components/Header/Header.tsx')
    const render = (isAuthenticated, user) => {
      const store = configureStore({ reducer: { authReducer: () => ({ isAuthenticated, user }) } })
      return renderToString(
        React.createElement(Provider, { store },
          React.createElement(MemoryRouter, null, React.createElement(Header)),
        ),
      )
    }

    assert.match(render(false, null), /href="\/login"/)
    assert.match(render(true, { full_name: 'Ada Lovelace' }), />AL</)
    assert.match(render(true, { full_name: 'Ada' }), />A</)
    assert.match(render(true, null), /Account menu/)
  } finally {
    await server.close()
  }
})
